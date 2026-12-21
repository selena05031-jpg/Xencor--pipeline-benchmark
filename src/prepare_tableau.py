"""
prepare_tableau.py
Turn the raw trials CSV into clean, Tableau-ready tables.

Usage:
    python src/prepare_tableau.py --input data/raw/bispecific_trials.csv --outdir data/tableau

Outputs:
    trials.csv      one row per trial, with clean helper columns
    conditions.csv  one row per (trial, condition) pair
    -> In Tableau, connect both and relate them on nct_id.
"""

import argparse
from pathlib import Path

import pandas as pd

PHASE_ORDER = {"EARLY_PHASE1": 0.5, "PHASE1": 1, "PHASE2": 2, "PHASE3": 3, "PHASE4": 4}
PHASE_LABEL = {0.5: "Early Phase 1", 1: "Phase 1", 2: "Phase 2", 3: "Phase 3", 4: "Phase 4"}

STATUS_GROUP = {
    "RECRUITING": "Active", "ACTIVE_NOT_RECRUITING": "Active",
    "NOT_YET_RECRUITING": "Active", "ENROLLING_BY_INVITATION": "Active",
    "COMPLETED": "Completed",
    "TERMINATED": "Stopped", "WITHDRAWN": "Stopped", "SUSPENDED": "Stopped",
}

# Simple keyword rules; refine these as you look at the data.
AREA_KEYWORDS = {
    "Oncology": ["cancer", "tumor", "tumour", "carcinoma", "lymphoma", "leukemia",
                 "myeloma", "sarcoma", "melanoma", "neoplasm", "malignan", "glioma"],
    "Autoimmune": ["lupus", "arthritis", "sjogren", "sjögren", "sclerosis", "myositis",
                   "colitis", "crohn", "psoriasis", "myasthenia", "vasculitis", "autoimmune"],
    "Hematology (non-cancer)": ["hemophilia", "haemophilia"],
}

MECHANISM_KEYWORDS = {
    "CD3 T-cell engager": ["cd3", "epcoritamab", "mosunetuzumab", "glofitamab", "teclistamab",
                           "elranatamab", "talquetamab", "blinatumomab", "tarlatamab",
                           "odronextamab", "linvoseltamab", "xaluritamig", "plamotamab"],
    "Checkpoint bispecific": ["pd-1", "pd1", "pd-l1", "ctla-4", "ctla4", "tigit", "lag-3",
                              "ak104", "cadonilimab", "ivonescimab", "rilvegostomig"],
}


def highest_phase(phases: str):
    if not isinstance(phases, str) or not phases:
        return None
    nums = [PHASE_ORDER[p] for p in phases.split("|") if p in PHASE_ORDER]
    return max(nums) if nums else None


def tag(text: str, rules: dict, default: str = "Other") -> str:
    text = text.lower()
    for label, words in rules.items():
        if any(w in text for w in words):
            return label
    return default


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/raw/bispecific_trials.csv")
    parser.add_argument("--outdir", default="data/tableau")
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    for col in ["start_date", "primary_completion_date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce", format="mixed")

    # Helper columns Tableau can filter and group by
    df["highest_phase_num"] = df["phases"].apply(highest_phase)
    df["highest_phase"] = df["highest_phase_num"].map(PHASE_LABEL).fillna("Not applicable")
    df["status_group"] = df["overall_status"].map(STATUS_GROUP).fillna("Other/Unknown")
    df["start_year"] = df["start_date"].dt.year.astype("Int64")
    df["is_industry"] = df["sponsor_class"].eq("INDUSTRY")

    text = (df["title"].fillna("") + " " + df["interventions"].fillna("") + " "
            + df["conditions"].fillna(""))
    df["therapeutic_area"] = text.apply(lambda t: tag(t, AREA_KEYWORDS))
    df["mechanism"] = text.apply(lambda t: tag(t, MECHANISM_KEYWORDS))
    df["n_interventions"] = df["interventions"].fillna("").str.split("|").apply(
        lambda x: len([i for i in x if i]))
    df["is_combination"] = df["n_interventions"] > 1

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    df.to_csv(outdir / "trials.csv", index=False)

    # Long table: one row per condition, so Tableau can count trials per disease
    cond = (df[["nct_id", "conditions"]].dropna()
            .assign(condition=lambda d: d["conditions"].str.split("|"))
            .explode("condition")[["nct_id", "condition"]])
    cond["condition"] = cond["condition"].str.strip()
    cond = cond[cond["condition"] != ""]
    cond.to_csv(outdir / "conditions.csv", index=False)

    print(f"Saved {len(df)} trials and {len(cond)} trial-condition rows to {outdir}/")
    print(df["therapeutic_area"].value_counts(), "\n")
    print(df["mechanism"].value_counts())


if __name__ == "__main__":
    main()
