# PII Detection & Data Quality Validation Pipeline

A Python pipeline that profiles messy customer data, detects PII, validates
data quality, cleans the data, and masks sensitive fields before sharing.

## Project structure

```
pii-detection-pipeline/
├── data/
│   ├── raw/                 # Original input, never modified
│   │   └── customers_raw.csv
│   └── processed/           # Pipeline outputs (cleaned & masked CSVs)
├── reports/                 # Text reports produced by each step
├── src/
│   ├── config.py            # Paths, schema and validation rules
│   └── utils.py             # Logging, loading and saving helpers
├── tests/                   # Pytest tests
├── logs/                    # Run logs (not committed)
├── requirements.txt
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
pytest            # confirms the setup works
```

## Pipeline steps

| Part | Step | Deliverable | Status |
|---|---|---|---|
| 1 | Data quality profiling | `reports/data_quality_report.txt` | ⏳ |
| 2 | PII detection | `reports/pii_detection_report.txt` | ⏳ |
| 3 | Validation | `reports/validation_results.txt` | ⏳ |
| 4 | Cleaning | `reports/cleaning_log.txt`, `data/processed/customers_cleaned.csv` | ⏳ |
| 5 | Masking | `reports/masked_sample.txt`, `data/processed/customers_masked.csv` | ⏳ |
| 6 | End-to-end pipeline | `reports/pipeline_execution_report.txt` | ⏳ |
| 7 | Reflection | `reflection.md` | ⏳ |

## Design principles

- **Raw data is read-only.** Every step writes new files; the original is kept for auditing.
- **Rules live in one place** (`src/config.py`), so changing a rule never means hunting through code.
- **Load everything as text first**, so type problems are found, not hidden.
