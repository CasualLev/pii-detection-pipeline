"""
Part 5 - PII masking.

Each mask_* function masks ONE value. Empty values stay empty
(masking "nothing" would make it look like data exists).

    Names:    John               -> J***
    Email:    john.doe@gmail.com -> j***@gmail.com
    Phone:    555-123-4567       -> ***-***-4567
    Address:  anything           -> [MASKED ADDRESS]
    DOB:      1985-03-15         -> 1985-**-**
    Income:   117447.43          -> 100k-150k   (extra: banded, see notebook)
"""
import pandas as pd

INCOME_BAND_SIZE = 50_000


def keep_empty(mask_function):
    """Decorator: if the value is empty, return it unchanged instead of masking."""
    def wrapper(value):
        if pd.isna(value) or str(value).strip() == "":
            return pd.NA
        return mask_function(str(value))
    return wrapper


@keep_empty
def mask_name(name: str) -> str:
    return name[0] + "***"


@keep_empty
def mask_email(email: str) -> str:
    local_part, domain = email.split("@", 1)
    return f"{local_part[0]}***@{domain}"


@keep_empty
def mask_phone(phone: str) -> str:
    return "***-***-" + phone[-4:]


@keep_empty
def mask_address(address: str) -> str:
    return "[MASKED ADDRESS]"


@keep_empty
def mask_dob(dob: str) -> str:
    return dob[:4] + "-**-**"  # keep the year only


@keep_empty
def mask_income(income: str) -> str:
    low = int(float(income) // INCOME_BAND_SIZE * INCOME_BAND_SIZE)
    high = low + INCOME_BAND_SIZE
    return f"{low // 1000}k-{high // 1000}k"


COLUMN_MASKS = {
    "first_name": mask_name,
    "last_name": mask_name,
    "email": mask_email,
    "phone": mask_phone,
    "address": mask_address,
    "date_of_birth": mask_dob,
    "income": mask_income,
}


def mask_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Return a masked COPY of df; columns not listed in COLUMN_MASKS are kept as they are."""
    masked = df.copy()
    for col, mask in COLUMN_MASKS.items():
        masked[col] = df[col].apply(mask)
    return masked