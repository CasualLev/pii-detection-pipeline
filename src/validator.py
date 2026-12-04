"""
Part 3 - Data validator built with Pandera.

The schema turns every rule from the project spec into a check.
It validates data loaded AS TEXT (via load_raw_data), so the same
schema works on the raw file and on the cleaned file.

Used by:
    notebooks/03_validation.ipynb   (raw data)
    notebooks/04_cleaning.ipynb     (re-check after cleaning)
    the end-to-end pipeline         (Part 6)
"""
from datetime import date, datetime

import pandas as pd
import pandera.pandas as pa
from pandera import Check

from src.config import (
    ADDRESS_MAX_LEN,
    ADDRESS_MIN_LEN,
    DATE_FORMAT,
    INCOME_MAX,
    INCOME_MIN,
    MAX_AGE_YEARS,
    NAME_MAX_LEN,
    NAME_MIN_LEN,
    VALID_ACCOUNT_STATUSES,
)

# Letters only, but allow names joined by an apostrophe or hyphen (O'Brien, Smith-Jones)
NAME_PATTERN = r"^[A-Za-z]+(?:['-][A-Za-z]+)*$"
EMAIL_PATTERN = r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$"
PHONE_PATTERN = r"^\d{3}-\d{3}-\d{4}$"  # the normalised format we require


# --- Small helper functions used inside the checks ---------------------------
def parse_date(value):
    """Return a date if value is a real YYYY-MM-DD date, otherwise None."""
    try:
        return datetime.strptime(str(value), DATE_FORMAT).date()
    except ValueError:
        return None


def is_valid_date(value) -> bool:
    return parse_date(value) is not None


def is_not_in_future(value) -> bool:
    parsed = parse_date(value)
    return parsed is None or parsed <= date.today()  # invalid dates are caught by is_valid_date


def is_realistic_age(value) -> bool:
    parsed = parse_date(value)
    return parsed is None or (date.today() - parsed).days / 365.25 <= MAX_AGE_YEARS


def is_number(value) -> bool:
    return pd.notna(pd.to_numeric(value, errors="coerce"))


def to_number(value) -> float:
    return pd.to_numeric(value, errors="coerce")


# --- The schema ----------------------------------------------------------------
def name_column() -> pa.Column:
    return pa.Column(str, nullable=False, checks=[
        Check.str_length(NAME_MIN_LEN, NAME_MAX_LEN, error="length 2-50"),
        Check.str_matches(NAME_PATTERN, error="alphabetic only"),
    ])


def build_schema() -> pa.DataFrameSchema:
    """One entry per column; each check carries a readable error name."""
    return pa.DataFrameSchema(
        columns={
            "customer_id": pa.Column(str, nullable=False, unique=True, checks=[
                Check(is_number, element_wise=True, error="is integer"),
                Check(lambda x: to_number(x) > 0, element_wise=True, error="positive"),
            ]),
            "first_name": name_column(),
            "last_name": name_column(),
            "email": pa.Column(str, nullable=False, checks=[
                Check.str_matches(EMAIL_PATTERN, error="valid email format"),
            ]),
            "phone": pa.Column(str, nullable=False, checks=[
                Check.str_matches(PHONE_PATTERN, error="format XXX-XXX-XXXX"),
            ]),
            "date_of_birth": pa.Column(str, nullable=False, checks=[
                Check(is_valid_date, element_wise=True, error="valid YYYY-MM-DD date"),
                Check(is_not_in_future, element_wise=True, error="not in the future"),
                Check(is_realistic_age, element_wise=True, error=f"age <= {MAX_AGE_YEARS}"),
            ]),
            "address": pa.Column(str, nullable=False, checks=[
                Check.str_length(ADDRESS_MIN_LEN, ADDRESS_MAX_LEN, error="length 10-200"),
            ]),
            # Income is optional (nullable): a customer may not disclose it.
            # When it IS present, it must be a sensible number.
            "income": pa.Column(str, nullable=True, checks=[
                Check(is_number, element_wise=True, error="is numeric"),
                Check(lambda x: INCOME_MIN <= to_number(x) <= INCOME_MAX,
                      element_wise=True, error="between 0 and 10M"),
            ]),
            "account_status": pa.Column(str, nullable=False, checks=[
                Check.isin(VALID_ACCOUNT_STATUSES, error="allowed status"),
            ]),
            "created_date": pa.Column(str, nullable=False, checks=[
                Check(is_valid_date, element_wise=True, error="valid YYYY-MM-DD date"),
                Check(is_not_in_future, element_wise=True, error="not in the future"),
            ]),
        },
        strict=True,  # fail if unexpected columns appear
        coerce=True,  # treat every value as text before checking
    )


# --- Run the validation ----------------------------------------------------------
def validate(df: pd.DataFrame) -> pd.DataFrame:
    """
    Validate df and return one row per failure:
        row_index | customer_id | column | check | failure_case
    An empty table means every rule passed.
    """
    try:
        build_schema().validate(df, lazy=True)  # lazy=True -> collect ALL errors, don't stop at the first
        return pd.DataFrame(columns=["row_index", "customer_id", "column", "check", "failure_case"])
    except pa.errors.SchemaErrors as err:
        failures = err.failure_cases.rename(columns={"index": "row_index"})

    # Rename Pandera's built-in check names to readable ones
    failures["check"] = failures["check"].replace({"not_nullable": "not empty", "field_uniqueness": "unique"})
    failures["customer_id"] = failures["row_index"].map(df["customer_id"])
    failures = failures[["row_index", "customer_id", "column", "check", "failure_case"]]
    return failures.sort_values(["row_index", "column"]).reset_index(drop=True)