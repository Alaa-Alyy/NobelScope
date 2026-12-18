"""One-command pipeline: runs every team stage in order, from the raw
snapshots to the final integrated dataset.

    python -m src.pipeline

Every stage logs its start, success/failure and duration to the shared
UTC log at logs/pipeline.log (see config.yaml -> paths.log). A stage
failure stops the run immediately rather than continuing on bad input.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable

from .api_fetch import configure_utc_logger, load_config, run_api_extraction
from .nobel_api_transform import run_transformation
from .integration import run_integration
from .validation import run_validation, write_validation_report
from .publish import run_publish
from .personal_twist import run_personal_twist
from .schema_check import run_schema_check
from . import person3

ROOT = Path(__file__).resolve().parents[1]


def _run_stage(logger, name: str, fn: Callable[[], Any]) -> Any:
    logger.info("Stage start: %s", name)
    started = time.monotonic()
    try:
        result = fn()
    except Exception:
        logger.exception("Stage failed: %s", name)
        raise
    logger.info("Stage done: %s (%.1fs)", name, time.monotonic() - started)
    return result


def run_pipeline() -> dict[str, Any]:
    """Run the full pipeline and return each stage's result, keyed by stage name."""
    import person4.cleaning as person4_cleaning
    import person5.run as person5_run

    config = load_config()
    logger = configure_utc_logger(ROOT / config["paths"]["log"], name="pipeline")

    logger.info("Pipeline start")
    results: dict[str, Any] = {}
    results["person2_api_extraction"] = _run_stage(
        logger, "person2_api_extraction", lambda: run_api_extraction(offline=True)
    )
    results["person2_nobel_transform"] = _run_stage(
        logger, "person2_nobel_transform", run_transformation
    )
    results["person3_wikipedia_and_text"] = _run_stage(
        logger, "person3_wikipedia_and_text", person3.main
    )
    results["person4_cleaning"] = _run_stage(
        logger, "person4_cleaning", person4_cleaning.run
    )
    results["person5_transformation"] = _run_stage(
        logger, "person5_transformation", person5_run.run
    )
    results["person2_integration"] = _run_stage(
        logger, "person2_integration", run_integration
    )
    results["person6_validation"] = _run_stage(
        logger, "person6_validation", run_validation
    )
    write_validation_report(results["person6_validation"], ROOT / "reports/validation_report.md")
    if not results["person6_validation"].passed:
        logger.error("Pipeline stopped: validation failed, refusing to publish.")
        raise ValueError("Validation failed; see reports/validation_report.md for details.")
    results["person6_publish"] = _run_stage(
        logger, "person6_publish", run_publish
    )
    results["person6_personal_twist"] = _run_stage(
        logger, "person6_personal_twist", run_personal_twist
    )
    results["person6_schema_check"] = _run_stage(
        logger, "person6_schema_check", run_schema_check
    )

    integration_result = results["person2_integration"]
    ms = integration_result.merge_stats
    logger.info(
        "Pipeline complete: rows=%s matched=%s unmatched=%s validation_passed=%s",
        ms["nobel_rows_after"],
        ms["matched_count"],
        ms["unmatched_count"],
        results["person6_validation"].passed,
    )
    print(
        f"Pipeline complete: rows={ms['nobel_rows_after']}, "
        f"matched={ms['matched_count']}, unmatched={ms['unmatched_count']}, "
        f"validation_passed={results['person6_validation'].passed}"
    )
    return results


def main() -> None:
    run_pipeline()


if __name__ == "__main__":
    main()
