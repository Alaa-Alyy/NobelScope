"""Person 6 - Personal twist: this team's unique parameter, per the assignment's
anti-copy rule ("each team gets a unique parameter... so no two submissions share
a dataset"). Our twist is the award-year window in config.yaml -> team_date_range.

This does not restrict the published dataset (data/final/nobel_final.csv keeps the
full 1901-2025 history, since several defense questions and figures need it) - it
adds a focused report on our assigned window, computed from that same final file.

    python -m src.personal_twist
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .api_fetch import configure_utc_logger, load_config

ROOT = Path(__file__).resolve().parents[1]


def build_twist_report(final_df: pd.DataFrame, start_year: int, end_year: int) -> str:
    window = final_df[(final_df["award_year"] >= start_year) & (final_df["award_year"] <= end_year)]
    total = len(final_df)

    by_category = window["category"].value_counts().sort_index()
    by_country = (
        window["country_current_standardized"].value_counts().head(10)
    )

    lines = [
        "# Personal Twist: Modern Era (2000-2025)",
        "",
        f"Assigned window (`config.yaml` -> `team_date_range`): **{start_year}-{end_year}**.",
        "",
        f"{len(window)} of {total} published prize rows ({len(window) / total:.1%}) fall in this window.",
        "The full 1901-2025 dataset is still published in full; this report is an extra,",
        "focused look at our assigned slice, not a filter applied to the final file.",
        "",
        "## Laureates per category, 2000-2025",
        "",
        "| Category | Rows |",
        "| --- | --- |",
    ]
    for category, count in by_category.items():
        lines.append(f"| {category} | {count} |")

    lines += [
        "",
        "## Top 10 countries, 2000-2025",
        "",
        "| Country | Rows |",
        "| --- | --- |",
    ]
    for country, count in by_country.items():
        lines.append(f"| {country} | {count} |")

    return "\n".join(lines) + "\n"


def run_personal_twist(final_input: Path | None = None, report_output: Path | None = None) -> Path:
    config = load_config()
    logger = configure_utc_logger(ROOT / config["paths"]["log"], name="person6.personal_twist")

    window = config.get("team_date_range", {})
    start_year, end_year = window.get("start"), window.get("end")
    if start_year is None or end_year is None:
        raise ValueError("config.yaml -> team_date_range.start/end must be set (this team's personal twist).")

    final_path = final_input or (ROOT / "data/final/nobel_final.csv")
    final_df = pd.read_csv(final_path, encoding="utf-8")

    report_path = report_output or (ROOT / "reports/personal_twist_report.md")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(build_twist_report(final_df, start_year, end_year), encoding="utf-8")

    logger.info("Personal twist report written: window=%s-%s -> %s", start_year, end_year, report_path)
    return report_path


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final-input", type=Path, default=None)
    parser.add_argument("--report-output", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    report_path = run_personal_twist(args.final_input, args.report_output)
    print(f"Personal twist report written: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
