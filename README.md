
# Xencor Pipeline Benchmark

**Question:** How do clinical-development timelines differ by drug modality, and what does that imply for Xencor's pipeline, especially its move of CD3 bispecifics from oncology into autoimmune disease?

**Status:** 🚧 In progress — Step 1 (data collection) complete.

## Data
- [ClinicalTrials.gov API v2](https://clinicaltrials.gov/data-api/api): trial phases, dates, status, sponsors
- [Xencor pipeline](https://xencor.com/pipeline/): programs to benchmark

## Method (planned)
1. Pull trials by intervention type (bispecifics, monoclonal antibodies, etc.)
2. Tag each trial by modality and therapeutic area
3. Survival analysis (Kaplan-Meier, Cox model) of phase-to-phase timelines
4. Map Xencor's programs onto comparable-program benchmarks

## How to run
```bash
pip install -r requirements.txt
python src/fetch_trials.py --query "bispecific" --out data/raw/bispecific_trials.csv
```

## Limitations
Public data only: no efficacy, safety, or internal company data. Results are benchmarks, not forecasts for specific drugs.
