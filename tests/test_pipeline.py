"""Tests for Part 6: the pipeline succeeds on real data and fails safely on bad input."""
from src.config import RAW_FILE
from src.pipeline import run_pipeline


def test_pipeline_succeeds_and_writes_all_outputs(tmp_path):
    ok = run_pipeline(RAW_FILE, processed_dir=tmp_path, reports_dir=tmp_path)
    assert ok
    assert (tmp_path / "customers_cleaned.csv").exists()
    assert (tmp_path / "customers_masked.csv").exists()
    assert "Status:   SUCCESS" in (tmp_path / "pipeline_execution_report.txt").read_text()


def test_missing_input_fails_without_crashing(tmp_path):
    ok = run_pipeline(tmp_path / "does_not_exist.csv", processed_dir=tmp_path, reports_dir=tmp_path)
    assert not ok
    report = (tmp_path / "pipeline_execution_report.txt").read_text()
    assert "Status:   FAILED" in report
    assert "FileNotFoundError" in report