"""
Small helpers shared by every step of the pipeline: logging, loading, saving.
"""
import logging
from pathlib import Path

import pandas as pd

from src.config import EXPECTED_COLUMNS, LOGS_DIR


def get_logger(name: str) -> logging.Logger:
    """Return a logger that writes to the console and to logs/pipeline.log."""
    logger = logging.getLogger(name)
    if logger.handlers:  # already set up, don't add duplicate handlers
        return logger

    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    logger.addHandler(console)

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(LOGS_DIR / "pipeline.log", encoding="utf-8")
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)

    return logger


def load_raw_data(path: Path) -> pd.DataFrame:
    """
    Load the CSV with EVERY column as text.

    Why text? If pandas guesses types, it silently changes the data:
    '1990-13-05' could become NaT and '12345' could become a number.
    We want to SEE the raw mess first, then convert on purpose.
    keep_default_na=False keeps 'N/A' as the literal text it is,
    and only truly empty cells become missing.
    """
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])

    missing = set(EXPECTED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Input file is missing expected columns: {sorted(missing)}")

    return df


def save_report(text: str, path: Path) -> None:
    """Write a plain-text report, creating the folder if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
