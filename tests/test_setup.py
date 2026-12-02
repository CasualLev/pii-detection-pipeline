"""Smoke tests: confirm the project is wired up correctly before we build on it."""
from src.config import EXPECTED_COLUMNS, RAW_FILE
from src.utils import load_raw_data


def test_raw_file_exists():
    assert RAW_FILE.exists()


def test_raw_data_loads_with_expected_columns():
    df = load_raw_data(RAW_FILE)
    assert list(df.columns) == EXPECTED_COLUMNS
    assert len(df) > 0
