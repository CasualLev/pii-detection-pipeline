"""
Reusable PII detection (the regex part of Part 2).

Used by the pipeline twice:
    - on the cleaned data  -> how much PII are we handling?
    - on the masked data   -> did any PII leak through masking? (should be 0)
"""
import pandas as pd

PII_PATTERNS = {
    "email":       r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    "phone":       r"(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
    "ssn":         r"\b\d{3}-\d{2}-\d{4}\b",
    "credit_card": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
}


def scan_for_pii(df: pd.DataFrame) -> dict[str, int]:
    """Count cells in ANY column that contain each PII pattern."""
    text = df.astype(str)
    return {
        name: int(sum(text[col].str.contains(pattern).sum() for col in text.columns))
        for name, pattern in PII_PATTERNS.items()
    }