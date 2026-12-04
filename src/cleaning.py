"""
Part 4 - Data cleaning.

Strategy (applied to every column):
    1. FIX what can be fixed without guessing  (spaces, case, formats)
    2. FLAG what cannot be fixed               (value set to empty + reason in dq_issues)
    3. NEVER delete rows and NEVER invent data (no fake placeholders)

Each clean_* function takes a column (Series) and returns the cleaned column.
clean_dataframe() runs them all and builds the change log automatically
by comparing each column before and after.
"""
import re
from datetime import date, datetime

import numpy as np
import pandas as pd

from src.config import (
    ADDRESS_MAX_LEN,
    ADDRESS_MIN_LEN,
    DATE_FORMAT,
    EXPECTED_COLUMNS,
    INCOME_MAX,
    INCOME_MIN,
    MAX_AGE_YEARS,
    NAME_MAX_LEN,
    NAME_MIN_LEN,
    VALID_ACCOUNT_STATUSES,
)
from src.validator import EMAIL_PATTERN, NAME_PATTERN

# Date formats we accept as input, tried in this order.
# Slash dates are read as US-style month/day/year (the addresses are all US).
INPUT_DATE_FORMATS = ["%Y-%m-%d", "%B %d, %Y", "%m/%d/%Y", "%d-%m-%Y"]


# --- Column cleaners ------------------------------------------------------------
def clean_name(names: pd.Series) -> pd.Series:
    """Trim spaces and Title Case. Names with digits/symbols or bad length -> empty."""
    cleaned = names.str.strip().str.title()
    is_valid = (
        cleaned.str.fullmatch(NAME_PATTERN, na=False)
        & cleaned.str.len().between(NAME_MIN_LEN, NAME_MAX_LEN)
    )
    return cleaned.where(is_valid)  # where() keeps valid values, sets the rest to NaN


def clean_email(emails: pd.Series) -> pd.Series:
    """Trim and lowercase. Invalid emails -> empty (we can't guess the real address)."""
    cleaned = emails.str.strip().str.lower()
    return cleaned.where(cleaned.str.fullmatch(EMAIL_PATTERN, na=False))


def format_phone(value):
    """Keep only digits, drop a leading US country code '1', format as XXX-XXX-XXXX."""
    if pd.isna(value):
        return np.nan
    digits = re.sub(r"\D", "", value)  # \D = anything that is not a digit
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return np.nan  # too short/long: not a real phone number
    return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"


def clean_phone(phones: pd.Series) -> pd.Series:
    return phones.apply(format_phone)


def parse_any_date(value):
    """Try each accepted input format; return a date, or None if none works."""
    if pd.isna(value):
        return None
    for fmt in INPUT_DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def clean_date_of_birth(dobs: pd.Series) -> pd.Series:
    """Standardise to YYYY-MM-DD. Impossible, future or age > 150 -> empty."""
    def clean_one(value):
        parsed = parse_any_date(value)
        if parsed is None or parsed > date.today():
            return np.nan
        if (date.today() - parsed).days / 365.25 > MAX_AGE_YEARS:
            return np.nan
        return parsed.strftime(DATE_FORMAT)
    return dobs.apply(clean_one)


def clean_created_date(dates: pd.Series) -> pd.Series:
    """Standardise to YYYY-MM-DD. Impossible or future -> empty."""
    def clean_one(value):
        parsed = parse_any_date(value)
        if parsed is None or parsed > date.today():
            return np.nan
        return parsed.strftime(DATE_FORMAT)
    return dates.apply(clean_one)


def clean_income(incomes: pd.Series) -> pd.Series:
    """Convert to a number. Negative or > $10M -> empty (could be a typo; don't guess)."""
    numbers = pd.to_numeric(incomes, errors="coerce")
    is_valid = numbers.between(INCOME_MIN, INCOME_MAX)
    return numbers.where(is_valid).round(2)


def clean_account_status(statuses: pd.Series) -> pd.Series:
    """Trim and lowercase. Anything still not allowed (closed, unknown) -> empty."""
    cleaned = statuses.str.strip().str.lower()
    return cleaned.where(cleaned.isin(VALID_ACCOUNT_STATUSES))


def clean_address(addresses: pd.Series) -> pd.Series:
    """Trim spaces. Placeholders like 'N/A' or too-short values like '1 A St' -> empty."""
    cleaned = addresses.str.strip()
    return cleaned.where(cleaned.str.len().between(ADDRESS_MIN_LEN, ADDRESS_MAX_LEN))


COLUMN_CLEANERS = {
    "first_name": clean_name,
    "last_name": clean_name,
    "email": clean_email,
    "phone": clean_phone,
    "date_of_birth": clean_date_of_birth,
    "address": clean_address,
    "income": clean_income,
    "account_status": clean_account_status,
    "created_date": clean_created_date,
}


# --- Duplicate IDs ----------------------------------------------------------------
def fix_duplicate_ids(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """
    The duplicate IDs belong to DIFFERENT customers, so no row is dropped.
    The first row keeps the ID; later rows get a new ID after the current maximum.
    The old -> new mapping is logged so the source system can be corrected.
    """
    df = df.copy()
    df["customer_id"] = df["customer_id"].astype(int)
    next_id = df["customer_id"].max() + 1
    log = []
    for row in df.index[df["customer_id"].duplicated(keep="first")]:
        old_id = df.at[row, "customer_id"]
        df.at[row, "customer_id"] = next_id
        log.append({"row_index": row, "customer_id": next_id, "column": "customer_id",
                    "old_value": old_id, "new_value": next_id, "action": "reassigned duplicate ID"})
        next_id += 1
    return df, log


# --- Whole-table cleaning -----------------------------------------------------------
def describe_change(old, new) -> str:
    if pd.isna(old):
        return None  # was already empty: nothing changed
    if pd.isna(new):
        return "removed invalid value (flagged)"
    if str(old) != str(new):
        return "fixed"
    return None


def clean_dataframe(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Clean every column and return:
        cleaned -> the clean data + dq_flag / dq_issues columns
        log     -> one row per changed value (row, column, old, new, action)
    """
    cleaned, log = fix_duplicate_ids(raw)

    for col, cleaner in COLUMN_CLEANERS.items():
        before = raw[col]
        after = cleaner(before)
        cleaned[col] = after
        for row in raw.index:
            action = describe_change(before[row], after[row])
            if action:
                log.append({"row_index": row, "customer_id": cleaned.at[row, "customer_id"],
                            "column": col, "old_value": before[row],
                            "new_value": after[row], "action": action})

    # Flag strategy: record WHY each row has empty values
    def issues_for_row(row):
        issues = []
        for col in COLUMN_CLEANERS:
            if pd.isna(cleaned.at[row, col]):
                issues.append(f"missing {col}" if pd.isna(raw.at[row, col]) else f"invalid {col}")
        return "; ".join(issues)

    cleaned["dq_issues"] = [issues_for_row(row) for row in cleaned.index]
    cleaned["dq_flag"] = cleaned["dq_issues"] != ""

    log_df = pd.DataFrame(log, columns=["row_index", "customer_id", "column",
                                        "old_value", "new_value", "action"])
    return cleaned[EXPECTED_COLUMNS + ["dq_flag", "dq_issues"]], log_df