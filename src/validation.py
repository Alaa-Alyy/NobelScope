"""Person 6 - Validation & Publishing: final-gate checks on the integrated dataset.

Runs after Person 2's integration stage and reports whether the data is
trustworthy enough to publish. Pulls in Person 5's age-at-award figures
(not present in the integration output) to check them too.

    python -m src.validation
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from .api_fetch import configure_utc_logger, load_config

ROOT = Path(__file__).resolve().parents[1]

# Fallback defaults; run_validation() prefers config.yaml -> thresholds when present.
VALID_PRIZE_SHARES = {1.0, 0.5, 1 / 3, 0.25}
VALID_CATEGORIES = {
    "Physics", "Chemistry", "Physiology or Medicine", "Literature", "Peace", "Economic Sciences",
}
MIN_AWARD_YEAR = 1901
MAX_AGE_AT_AWARD = 120


@dataclass
class ValidationResult:
    checks: dict[str, bool] = field(default_factory=dict)
    details: dict[str, str] = field(default_factory=dict)
    generated_at_utc: str = ""

    @property
    def passed(self) -> bool:
        return all(self.checks.values())


def _record(result: ValidationResult, name: str, passed: bool, detail: str) -> None:
    result.checks[name] = bool(passed)
    result.details[name] = detail


def load_validation_inputs(
    config: dict[str, Any],
    integrated_input: Path | None = None,
    transformed_input: Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load Person 2's integrated dataset and Person 5's transformed (age-at-award) dataset."""
    p2_out = config.get("person2_outputs", {})
    integrated_path = integrated_input or (ROOT / p2_out.get("integrated_csv", "data/interim/integrated_dataset.csv"))
    transformed_path = transformed_input or (ROOT / "person5/outputs/nobel_transformed.csv")

    integrated_df = pd.read_csv(integrated_path, encoding="utf-8")
    transformed_df = pd.read_csv(transformed_path, dtype=str, encoding="utf-8")
    return integrated_df, transformed_df


def run_validation(
    config_path: Path | None = None,
    integrated_input: Path | None = None,
    transformed_input: Path | None = None,
) -> ValidationResult:
    config = load_config(config_path)
    logger = configure_utc_logger(ROOT / config["paths"]["log"], name="person6.validation")

    thresholds = config.get("thresholds", {})
    min_award_year = thresholds.get("min_award_year", MIN_AWARD_YEAR)
    max_age_at_award = thresholds.get("max_age_at_award", MAX_AGE_AT_AWARD)
    valid_prize_shares = {round(v, 6) for v in thresholds.get("valid_prize_shares", VALID_PRIZE_SHARES)}

    df, transformed = load_validation_inputs(config, integrated_input, transformed_input)
    age = pd.to_numeric(transformed.set_index("laureate_prize_id")["age_at_award"], errors="coerce")
    age = age.reindex(df["laureate_prize_id"]).reset_index(drop=True)

    result = ValidationResult()

    # 1. Award year within the real history of the prize.
    bad_year = df.loc[(df["award_year"] < min_award_year) | df["award_year"].isna()]
    _record(
        result, "award_year_valid", len(bad_year) == 0,
        f"{len(bad_year)} row(s) with award_year < {min_award_year} or missing.",
    )

    # 2. Age at award is positive and realistic for individuals.
    individual_mask = df["laureate_type"] == "individual"
    bad_age = age[individual_mask][(age[individual_mask] <= 0) | (age[individual_mask] > max_age_at_award) | age[individual_mask].isna()]
    _record(
        result, "age_at_award_valid", len(bad_age) == 0,
        f"{len(bad_age)} individual row(s) with missing or out-of-range age_at_award (expected 0 < age <= {max_age_at_award}).",
    )

    # 3. Prize share is one of the four legal fractions.
    bad_share = df.loc[~df["prize_share_numeric"].round(6).isin(valid_prize_shares)]
    _record(
        result, "prize_share_valid", len(bad_share) == 0,
        f"{len(bad_share)} row(s) with prize_share_numeric outside {{1, 1/2, 1/3, 1/4}}.",
    )

    # 4. Every laureate has a known prize category.
    bad_category = df.loc[df["category"].isna() | ~df["category"].isin(VALID_CATEGORIES)]
    _record(
        result, "category_present_and_known", len(bad_category) == 0,
        f"{len(bad_category)} row(s) with missing or unrecognized category.",
    )

    # 5. No duplicate prize-level records.
    dup_count = int(df["laureate_prize_id"].duplicated().sum())
    _record(
        result, "no_duplicate_laureate_prize_id", dup_count == 0,
        f"{dup_count} duplicate laureate_prize_id value(s).",
    )

    # 6. Population figures, where present, are never negative.
    neg_pop = df.loc[df["population"].notna() & (df["population"] < 0)]
    _record(
        result, "population_non_negative", len(neg_pop) == 0,
        f"{len(neg_pop)} row(s) with a negative population value.",
    )

    # 7. Row count is preserved end to end (no silent row loss or duplication).
    expected_rows = 1036
    _record(
        result, "row_count_matches_known_total", len(df) == expected_rows,
        f"Integrated dataset has {len(df)} row(s); expected {expected_rows}.",
    )

    # 8. Every unmatched row documents why it is unmatched.
    unmatched = df.loc[df["population_merge_status"] != "matched"]
    missing_reason = unmatched.loc[unmatched["unmatched_reason"].isna()]
    _record(
        result, "unmatched_rows_have_reason", len(missing_reason) == 0,
        f"{len(missing_reason)} of {len(unmatched)} unmatched row(s) are missing an unmatched_reason.",
    )

    # 9. Matched + unmatched accounts for every row (no record falls through the merge).
    matched_count = int((df["population_merge_status"] == "matched").sum())
    _record(
        result, "matched_and_unmatched_cover_all_rows", matched_count + len(unmatched) == len(df),
        f"matched={matched_count}, unmatched={len(unmatched)}, total={len(df)}.",
    )

    # 10. Prize shares for a single award (year + category) sum to ~1.
    share_sums = df.groupby(["award_year", "category"])["prize_share_numeric"].sum()
    bad_sums = share_sums[(share_sums < 0.99) | (share_sums > 1.01)]
    _record(
        result, "prize_share_sums_to_one_per_award", len(bad_sums) == 0,
        f"{len(bad_sums)} award(s) (year+category) whose prize_share_numeric does not sum to ~1.",
    )

    # 11. Birth year, where present, is not later than the award year.
    bad_birth = df.loc[df["birth_year"].notna() & (df["birth_year"] > df["award_year"])]
    _record(
        result, "birth_year_before_award_year", len(bad_birth) == 0,
        f"{len(bad_birth)} row(s) with birth_year after award_year.",
    )

    # 12. Organizations never get an individual age-at-award value.
    org_mask = df["laureate_type"] == "organization"
    bad_org_age = age[org_mask].dropna()
    _record(
        result, "organizations_have_no_age", len(bad_org_age) == 0,
        f"{len(bad_org_age)} organization row(s) unexpectedly carry an age_at_award value.",
    )

    result.generated_at_utc = datetime.now(timezone.utc).isoformat()
    logger.info(
        "Validation complete: checks=%d passed=%d failed=%s",
        len(result.checks),
        sum(result.checks.values()),
        [name for name, ok in result.checks.items() if not ok] or "none",
    )
    return result


def write_validation_report(result: ValidationResult, report_path: Path) -> Path:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Validation Report",
        "",
        f"Generated (UTC): `{result.generated_at_utc}`",
        "",
        f"**Overall: {'PASSED' if result.passed else 'FAILED'}** "
        f"({sum(result.checks.values())}/{len(result.checks)} checks passed)",
        "",
        "| # | Check | Result | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for i, name in enumerate(result.checks, start=1):
        status = "PASS" if result.checks[name] else "FAIL"
        lines.append(f"| {i} | `{name}` | {status} | {result.details[name]} |")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--integrated-input", type=Path, default=None)
    parser.add_argument("--transformed-input", type=Path, default=None)
    parser.add_argument("--report-output", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    result = run_validation(
        config_path=args.config,
        integrated_input=args.integrated_input,
        transformed_input=args.transformed_input,
    )
    report_path = args.report_output or (ROOT / "reports/validation_report.md")
    write_validation_report(result, report_path)
    print(
        f"Validation complete: {sum(result.checks.values())}/{len(result.checks)} checks passed, "
        f"passed={result.passed}"
    )
    if not result.passed:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
