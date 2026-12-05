"""
Part 6 - End-to-end pipeline.

    Load -> Clean -> Validate -> Detect PII -> Mask -> Save -> Report

Run from the project root:
    python -m src.pipeline
    python -m src.pipeline --input path/to/other.csv

Exit code 0 = success, 1 = failure (so a scheduler such as cron or Airflow
can tell whether the run worked).
"""
import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

from src.cleaning import clean_dataframe
from src.config import EXPECTED_COLUMNS, PROCESSED_DATA_DIR, RAW_FILE, REPORTS_DIR
from src.masking import mask_dataframe
from src.pii_scan import scan_for_pii
from src.utils import get_logger, load_raw_data, save_report
from src.validator import validate

logger = get_logger("pipeline")


class QualityGateError(Exception):
    """Raised when the data is not safe or good enough to publish."""


def pass_rate(failures, df) -> float:
    return (len(df) - failures["row_index"].nunique()) / len(df)


def run_pipeline(input_file: Path = RAW_FILE,
                 processed_dir: Path = PROCESSED_DATA_DIR,
                 reports_dir: Path = REPORTS_DIR) -> bool:
    """Run every step in order. Returns True on success, False on failure."""
    started = datetime.now()
    steps = []      # one entry per step: name, status, seconds, details
    metrics = {}    # numbers for the report
    data = {}       # DataFrames passed from step to step

    def run_step(name, func):
        """Run one step, time it, log it, and record the result."""
        logger.info("START  %s", name)
        t0 = time.perf_counter()
        details = func()
        seconds = time.perf_counter() - t0
        steps.append({"step": name, "status": "OK", "seconds": seconds, "details": details})
        logger.info("DONE   %s (%.2fs) - %s", name, seconds, details)

    # --- The steps ---------------------------------------------------------
    def load():
        data["raw"] = load_raw_data(input_file)
        metrics["rows_in"] = len(data["raw"])
        return f"{len(data['raw'])} rows from {input_file.name}"

    def clean():
        data["cleaned"], data["log"] = clean_dataframe(data["raw"])
        metrics["values_changed"] = len(data["log"])
        metrics["rows_flagged"] = int(data["cleaned"]["dq_flag"].sum())
        return f"{len(data['log'])} values changed, {metrics['rows_flagged']} rows flagged"

    def validate_step():
        before = validate(data["raw"])
        after = validate(data["cleaned"][EXPECTED_COLUMNS])
        metrics["failures_before"], metrics["failures_after"] = len(before), len(after)
        metrics["pass_rate_before"] = pass_rate(before, data["raw"])
        metrics["pass_rate_after"] = pass_rate(after, data["cleaned"])

        # Quality gate 1: every remaining failure must be a row we flagged
        flagged_rows = set(data["cleaned"].index[data["cleaned"]["dq_flag"]])
        unexplained = set(after["row_index"]) - flagged_rows
        if unexplained:
            raise QualityGateError(f"{len(unexplained)} rows fail validation but are not flagged")
        return (f"pass rate {metrics['pass_rate_before']:.1%} -> {metrics['pass_rate_after']:.1%}, "
                "all remaining failures are flagged")

    def detect_pii():
        metrics["pii_found"] = scan_for_pii(data["cleaned"])
        return f"PII cells found: {metrics['pii_found']}"

    def mask():
        data["masked"] = mask_dataframe(data["cleaned"])
        metrics["pii_after_masking"] = scan_for_pii(data["masked"])

        # Quality gate 2: never publish masked data that still contains PII
        leaked = {k: v for k, v in metrics["pii_after_masking"].items() if v > 0}
        if leaked:
            raise QualityGateError(f"PII still present after masking: {leaked}")
        return "masked; re-scan found 0 PII cells"

    def save():
        processed_dir.mkdir(parents=True, exist_ok=True)
        cleaned_path = processed_dir / "customers_cleaned.csv"
        masked_path = processed_dir / "customers_masked.csv"
        data["cleaned"].to_csv(cleaned_path, index=False)
        data["masked"].to_csv(masked_path, index=False)
        metrics["outputs"] = [cleaned_path, masked_path]
        return f"saved {cleaned_path.name}, {masked_path.name}"

    # --- Run them, stop at the first failure ---------------------------------
    success = True
    try:
        for name, func in [("Load", load), ("Clean", clean), ("Validate", validate_step),
                           ("Detect PII", detect_pii), ("Mask", mask), ("Save", save)]:
            current = name
            run_step(name, func)
    except Exception as error:  # noqa: BLE001 - we want to report ANY failure
        success = False
        steps.append({"step": current, "status": "FAILED", "seconds": 0,
                      "details": f"{type(error).__name__}: {error}"})
        logger.exception("FAILED %s", current)

    # --- Report (always written, even when the run failed) ---------------------
    report_path = reports_dir / "pipeline_execution_report.txt"
    save_report(build_report(started, success, steps, metrics, input_file), report_path)
    logger.info("Report written to %s", report_path)
    logger.info("PIPELINE %s", "SUCCEEDED" if success else "FAILED")
    return success


def build_report(started, success, steps, metrics, input_file) -> str:
    finished = datetime.now()
    lines = [
        "PIPELINE EXECUTION REPORT",
        "=" * 60,
        f"Status:   {'SUCCESS' if success else 'FAILED'}",
        f"Input:    {input_file}",
        f"Started:  {started:%Y-%m-%d %H:%M:%S}",
        f"Finished: {finished:%Y-%m-%d %H:%M:%S}",
        f"Duration: {(finished - started).total_seconds():.2f}s",
        "", "STEPS", "-" * 60,
    ]
    for s in steps:
        lines.append(f"{s['step']:<11} {s['status']:<7} {s['seconds']:>6.2f}s  {s['details']}")

    if success:
        lines += [
            "", "DATA SUMMARY", "-" * 60,
            f"Rows in / out:            {metrics['rows_in']} / {metrics['rows_in']} (no rows deleted)",
            f"Values changed:           {metrics['values_changed']}",
            f"Rows flagged:             {metrics['rows_flagged']}",
            f"Rule failures:            {metrics['failures_before']} -> {metrics['failures_after']}",
            f"Pass rate:                {metrics['pass_rate_before']:.1%} -> {metrics['pass_rate_after']:.1%}",
            f"PII cells before masking: {metrics['pii_found']}",
            f"PII cells after masking:  {metrics['pii_after_masking']}",
            "", "QUALITY GATES", "-" * 60,
            "PASS  every remaining validation failure is a flagged row",
            "PASS  no PII detected in masked output",
            "", "OUTPUTS", "-" * 60,
            *[f"{p}" for p in metrics["outputs"]],
        ]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the PII data quality pipeline.")
    parser.add_argument("--input", type=Path, default=RAW_FILE, help="CSV file to process")
    args = parser.parse_args()
    sys.exit(0 if run_pipeline(args.input) else 1)


if __name__ == "__main__":
    main()