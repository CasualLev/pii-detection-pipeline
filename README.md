# PII Detection & Data Quality Validation Pipeline

A Python pipeline that profiles messy customer data, detects personally identifiable
information (PII), validates data quality, cleans the data, and masks sensitive
fields before sharing.

**Scenario:** a fintech company has collected customer data from multiple sources.
It is messy and full of sensitive information. This project turns it into a clean,
validated and safely masked dataset, with a report for every step.

## Results at a glance

| Metric | Result |
|---|---|
| Records processed | 220 (none deleted) |
| Validation pass rate | **60.0% → 74.5%** |
| Rule failures | 96 → 56 (all remaining failures are flagged for follow-up) |
| Values changed during cleaning | 84 (32 fixed, 48 flagged, 4 duplicate IDs reassigned) |
| PII cells after masking | **0** emails, **0** phones |
| Automated tests | 17 passing |

## Project structure

```
pii-detection-pipeline/
├── data/
│   ├── raw/
│   │   └── customers_raw.csv          # Original input, never modified
│   └── processed/
│       ├── customers_cleaned.csv      # Cleaned data + dq_flag / dq_issues columns
│       └── customers_masked.csv       # Masked data, safe to share
├── notebooks/                         # Exploration and analysis, one per part
│   ├── 1_data_quality_profiling.ipynb
│   ├── 2_pii_detection.ipynb
│   ├── 3_validation.ipynb
│   ├── 4_cleaning.ipynb
│   └── 5_masking.ipynb
├── src/                               # Reusable code used by notebooks and pipeline
│   ├── config.py                      # Paths, schema and validation rules
│   ├── utils.py                       # Logging, loading and saving helpers
│   ├── validator.py                   # Pandera validation schema
│   ├── cleaning.py                    # Cleaning functions
│   ├── masking.py                     # Masking functions
│   ├── pii_scan.py                    # Regex PII detection
│   └── pipeline.py                    # End-to-end pipeline
├── tests/                             # Pytest tests for every module
├── reports/                           # Text reports produced by each part
├── logs/                              # Pipeline run logs (not committed)
├── reflection.md                      # Reflection and governance write-up
├── requirements.txt
├── pytest.ini
└── README.md
```

## Setup

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
pytest                                  # should show 17 passed
```

To use the virtual environment in Jupyter, register it as a kernel once:

```bash
python -m ipykernel install --user --name pii-pipeline --display-name "Python (pii-pipeline)"
```

Then select **Python (pii-pipeline)** as the kernel in each notebook.

## Run the pipeline

```bash
python -m src.pipeline                      # default input: data/raw/customers_raw.csv
python -m src.pipeline --input other.csv    # any CSV with the same schema
```

Steps: **Load → Clean → Validate → Detect PII → Mask → Save → Report**

- Exit code `0` = success, `1` = failure, so the pipeline can be scheduled with cron or Airflow
- The run **fails on purpose** if a quality gate fails:
  1. a row fails validation but was not flagged by cleaning
  2. any PII is detected in the masked output
- The report is written even when a run fails
- Logs: `logs/pipeline.log` · Report: `reports/pipeline_execution_report.txt`

## Run the notebooks

Start Jupyter from the project root:

```bash
python -m jupyter notebook
```

Open the notebooks in order (01 → 05) and use **Restart & Run All**.
Each notebook writes its report to `reports/`.

## Project parts

| Part | Step | Code | Deliverable | Status |
|---|---|---|---|---|
| 1 | Data quality profiling | `notebooks/1_data_quality_profiling.ipynb` | `reports/data_quality_report.txt` | ✅ |
| 2 | PII detection | `notebooks/2_pii_detection.ipynb` | `reports/pii_detection_report.txt` | ✅ |
| 3 | Validation | `src/validator.py`, `notebooks/3_validation.ipynb` | `reports/validation_results.txt` | ✅ |
| 4 | Cleaning | `src/cleaning.py`, `notebooks/4_cleaning.ipynb` | `reports/cleaning_log.txt`, `data/processed/customers_cleaned.csv` | ✅ |
| 5 | Masking | `src/masking.py`, `notebooks/5_masking.ipynb` | `reports/masked_sample.txt`, `data/processed/customers_masked.csv` | ✅ |
| 6 | End-to-end pipeline | `src/pipeline.py`, `src/pii_scan.py` | `reports/pipeline_execution_report.txt` | ✅ |
| 7 | Reflection & governance | — | `reflection.md` | ✅ |

## Cleaning strategy

| Situation | Action | Example |
|---|---|---|
| Correct value is certain | **Fix** | `"  Mark  "` → `Mark`, `(796) 800-5240` → `796-800-5240`, `March 25, 1972` → `1972-03-25` |
| Correct value is unknown | **Empty + flag** | DOB `1838-02-28`, email `not-an-email`, income `-15292.13` |
| Different customers share an ID | **Reassign + log** | Second customer `61` → new ID `221` |
| Delete rows | **Never** | Would lose real customers |
| Fill with placeholders | **Never** | Invents data and hides problems from validation |

Every flagged row has a `dq_flag = True` and a `dq_issues` column explaining why,
e.g. `invalid date_of_birth; missing phone`.

## Masking rules

| Field | Before | After |
|---|---|---|
| Names | `John` | `J***` |
| Email | `john.doe@gmail.com` | `j***@gmail.com` |
| Phone | `555-123-4567` | `***-***-4567` |
| Address | `9035 Oak Avenue, ...` | `[MASKED ADDRESS]` |
| Date of birth | `1985-03-15` | `1985-**-**` |
| Income *(extra)* | `117447.43` | `100k-150k` |

## Design principles

- **Raw data is read-only.** Every step writes new files, so any run can be repeated and audited.
- **Rules live in one place** (`src/config.py`), and cleaning and validation share the same regex patterns.
- **Load everything as text first**, so type problems are found, not silently converted.
- **Notebooks explore, `src/` runs.** Reusable logic lives in tested modules; the pipeline only connects them.
- **Fix only what is certain.** Anything else is flagged, never guessed.

## Tech stack

Python · pandas · Pandera · pytest · Jupyter

## Data note

The dataset is synthetic (all emails use `example.com` domains). The CSV files are
committed because they are project deliverables. In a real environment, raw and
cleaned customer data would never be stored in git: `customers_cleaned.csv` still
contains full PII and would need restricted access and encryption.