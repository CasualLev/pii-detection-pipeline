"""Tests for the Part 3 validator: good data passes, each kind of bad data fails."""
import pandas as pd

from src.validator import validate

GOOD_ROW = {
    "customer_id": "1", "first_name": "Linda", "last_name": "Smith",
    "email": "linda.smith@example.com", "phone": "450-428-3286",
    "date_of_birth": "1992-02-22", "address": "9035 Oak Avenue, Arlington, VA 22201",
    "income": "117447.43", "account_status": "active", "created_date": "2016-04-08",
}


def make_df(**changes):
    """One-row DataFrame based on GOOD_ROW, with some values changed."""
    return pd.DataFrame([{**GOOD_ROW, **changes}])


def failed_checks(df):
    failures = validate(df)
    return set(zip(failures["column"], failures["check"]))


def test_good_row_passes():
    assert validate(make_df()).empty


def test_missing_income_is_allowed():
    assert validate(make_df(income=None)).empty


def test_bad_values_are_caught():
    assert ("phone", "format XXX-XXX-XXXX") in failed_checks(make_df(phone="(796) 800-5240"))
    assert ("email", "valid email format") in failed_checks(make_df(email="not-an-email"))
    assert ("date_of_birth", "valid YYYY-MM-DD date") in failed_checks(make_df(date_of_birth="2024-02-30"))
    assert ("income", "between 0 and 10M") in failed_checks(make_df(income="-500"))
    assert ("account_status", "allowed status") in failed_checks(make_df(account_status="closed"))
    assert ("last_name", "alphabetic only") in failed_checks(make_df(last_name="O'Br13n"))


def test_real_apostrophe_name_passes():
    assert validate(make_df(last_name="O'Brien")).empty


def test_duplicate_ids_are_caught():
    df = pd.concat([make_df(), make_df()], ignore_index=True)
    assert ("customer_id", "unique") in failed_checks(df)