"""Tests for Part 4: each cleaner fixes what it can and empties what it can't."""
import pandas as pd

from src.cleaning import (
    clean_account_status,
    clean_date_of_birth,
    clean_income,
    clean_name,
    clean_phone,
    fix_duplicate_ids,
)


def test_phone_formats_are_normalised():
    raw = pd.Series(["(796) 800-5240", "525.663.5455", "+1-466-378-1509", "555-CALL-NOW", "12345"])
    cleaned = clean_phone(raw)
    assert cleaned[:3].tolist() == ["796-800-5240", "525-663-5455", "466-378-1509"]
    assert cleaned[3:].isna().all()  # not real phone numbers -> emptied


def test_names_are_trimmed_and_title_cased():
    assert clean_name(pd.Series(["  Mark  ", "JOSEPH", "martinez"])).tolist() == ["Mark", "Joseph", "Martinez"]
    assert clean_name(pd.Series(["O'Br13n", "Smith$"])).isna().all()


def test_dates_are_standardised():
    raw = pd.Series(["March 25, 1972", "12/18/1995", "21-04-1964"])
    assert clean_date_of_birth(raw).tolist() == ["1972-03-25", "1995-12-18", "1964-04-21"]
    assert clean_date_of_birth(pd.Series(["2024-02-30", "1838-02-28", "2034-07-25"])).isna().all()


def test_status_and_income():
    assert clean_account_status(pd.Series([" active ", "SUSPENDED"])).tolist() == ["active", "suspended"]
    assert clean_account_status(pd.Series(["closed"])).isna().all()
    assert clean_income(pd.Series(["-500", "48585388.93"])).isna().all()


def test_duplicate_ids_get_new_ids_and_no_row_is_dropped():
    df = pd.DataFrame({"customer_id": ["1", "2", "1"]})
    fixed, log = fix_duplicate_ids(df)
    assert len(fixed) == 3
    assert fixed["customer_id"].is_unique
    assert log[0]["old_value"] == 1 and log[0]["new_value"] == 3