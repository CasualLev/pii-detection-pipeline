"""Tests for Part 5: each mask matches the format in the spec."""
import pandas as pd

from src.masking import (
    mask_address,
    mask_dataframe,
    mask_dob,
    mask_email,
    mask_income,
    mask_name,
    mask_phone,
)


def test_masks_match_the_spec():
    assert mask_name("John") == "J***"
    assert mask_email("john.doe@gmail.com") == "j***@gmail.com"
    assert mask_phone("555-123-4567") == "***-***-4567"
    assert mask_address("9035 Oak Avenue, Arlington, VA 22201") == "[MASKED ADDRESS]"
    assert mask_dob("1985-03-15") == "1985-**-**"
    assert mask_income("117447.43") == "100k-150k"


def test_empty_values_stay_empty():
    assert pd.isna(mask_name(None))
    assert pd.isna(mask_address(""))


def test_original_values_never_survive():
    df = pd.DataFrame([{
        "first_name": "Linda", "last_name": "Smith", "email": "linda.smith@example.com",
        "phone": "450-428-3286", "address": "9035 Oak Avenue", "date_of_birth": "1992-02-22",
        "income": "117447.43", "account_status": "active",
    }])
    masked = mask_dataframe(df)
    for col in ["first_name", "last_name", "email", "phone", "address", "date_of_birth", "income"]:
        assert masked.at[0, col] != df.at[0, col]
    assert masked.at[0, "account_status"] == "active"  # non-PII is untouched