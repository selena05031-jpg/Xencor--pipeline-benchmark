"""
fetch_trials.py
Pull clinical trials from the ClinicalTrials.gov API v2 and save a clean CSV.

Usage:
    python fetch_trials.py --query "bispecific" --out data/raw/bispecific_trials.csv
"""

import argparse
import time
from pathlib import Path

import pandas as pd
import requests

API_URL = "https://clinicaltrials.gov/api/v2/studies"


def fetch_studies(query: str, max_pages: int = 50) -> list[dict]:
    """Fetch every study whose intervention matches `query`, following pagination."""
    studies, page_token = [], None
    for page in range(max_pages):
        params = {"query.intr": query, "pageSize": 1000, "format": "json"}
        if page_token:
            params["pageToken"] = page_token
        resp = requests.get(API_URL, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        studies.extend(data.get("studies", []))
        print(f"page {page + 1}: {len(studies)} studies so far")
        page_token = data.get("nextPageToken")
        if not page_token:
            break
        time.sleep(0.5)  # be polite to the API
    return studies


def flatten(study: dict) -> dict:
    """Turn one nested study record into a flat row."""
    p = study.get("protocolSection", {})
    ident = p.get("identificationModule", {})
    status = p.get("statusModule", {})
    design = p.get("designModule", {})
    sponsor = p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {})
    interventions = p.get("armsInterventionsModule", {}).get("interventions", [])
    return {
        "nct_id": ident.get("nctId"),
        "url": f"https://clinicaltrials.gov/study/{ident.get('nctId')}",
        "title": ident.get("briefTitle"),
        "overall_status": status.get("overallStatus"),
        "start_date": status.get("startDateStruct", {}).get("date"),
        "primary_completion_date": status.get("primaryCompletionDateStruct", {}).get("date"),
        "phases": "|".join(design.get("phases", [])),
        "conditions": "|".join(p.get("conditionsModule", {}).get("conditions", [])),
        "interventions": "|".join(i.get("name", "") for i in interventions),
        "sponsor": sponsor.get("name"),
        "sponsor_class": sponsor.get("class"),  # INDUSTRY, NIH, OTHER...
    }


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Parse dates and compute trial duration."""
    for col in ["start_date", "primary_completion_date"]:
        # Dates come as "2021-03" or "2021-03-15"; both parse fine.
        df[col] = pd.to_datetime(df[col], errors="coerce")
    df["duration_years"] = (
        (df["primary_completion_date"] - df["start_date"]).dt.days / 365.25
    ).round(2)
    return df.drop_duplicates("nct_id")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", default="bispecific")
    parser.add_argument("--out", default="data/raw/trials.csv")
    args = parser.parse_args()

    studies = fetch_studies(args.query)
    df = clean(pd.DataFrame([flatten(s) for s in studies]))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    print(f"Saved {len(df)} trials to {args.out}")
    print(df["overall_status"].value_counts().head())


if __name__ == "__main__":
    main()
