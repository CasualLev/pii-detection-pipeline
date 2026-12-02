"""
Central configuration for the PII pipeline.

Every path and every business rule lives here, so the other modules never
hard-code them. If a rule changes (e.g. a new account_status), you change
it in ONE place.
"""
from pathlib import Path

# --- Paths -------------------------------------------------------------------
# PROJECT_ROOT = the folder that contains src/, data/, reports/
PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
LOGS_DIR = PROJECT_ROOT / "logs"

RAW_FILE = RAW_DATA_DIR / "customers_raw.csv"
CLEANED_FILE = PROCESSED_DATA_DIR / "customers_cleaned.csv"
MASKED_FILE = PROCESSED_DATA_DIR / "customers_masked.csv"

# --- Expected schema ---------------------------------------------------------
EXPECTED_COLUMNS = [
    "customer_id",
    "first_name",
    "last_name",
    "email",
    "phone",
    "date_of_birth",
    "address",
    "income",
    "account_status",
    "created_date",
]

# --- Validation rules (from the project spec) --------------------------------
NAME_MIN_LEN, NAME_MAX_LEN = 2, 50
ADDRESS_MIN_LEN, ADDRESS_MAX_LEN = 10, 200
INCOME_MIN, INCOME_MAX = 0, 10_000_000
MAX_AGE_YEARS = 150
VALID_ACCOUNT_STATUSES = {"active", "inactive", "suspended"}
DATE_FORMAT = "%Y-%m-%d"  # YYYY-MM-DD

# --- PII classification -------------------------------------------------------
# Which columns hold personal data, and how sensitive each one is.
PII_COLUMNS = {
    "first_name": "Medium",
    "last_name": "Medium",
    "email": "High",
    "phone": "High",
    "date_of_birth": "High",
    "address": "High",
    "income": "High",  # financial data, not PII on its own but sensitive
}
