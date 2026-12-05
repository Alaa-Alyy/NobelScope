"""Person 6 - Publishing: assemble the final, one-row-per-prize dataset and
its data dictionary, and file rejected records under data/rejected/.

    python -m src.publish
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import pandas as pd

from .api_fetch import configure_utc_logger, load_config

ROOT = Path(__file__).resolve().parents[1]

# Columns kept from Person 2's integrated dataset (identity, award, country
# and population-match fields) plus the age/date fields only Person 5 computed.
INTEGRATED_COLUMNS = [
    "laureate_prize_id", "laureate_id", "prize_id", "laureate_type",
    "laureate_name", "full_name", "known_name", "organization_name", "gender",
    "birth_date", "birth_year", "birth_city", "birth_country_current",
    "death_date", "death_city", "death_country_current",
    "award_year", "date_awarded", "category", "prize_status",
    "prize_motivation", "prize_share", "prize_share_numeric",
    "prize_amount", "prize_amount_adjusted",
    "laureate_prize_count", "is_multiple_prize_laureate",
    "country_current", "country_current_standardized", "country_iso3",
    "country_mapping_status", "country_missing_reason",
    "population", "wb_country_name", "population_merge_status", "unmatched_reason",
]
TRANSFORMED_COLUMNS = [
    "laureate_prize_id", "age_at_award", "age_status",
    "birth_date_iso", "death_date_iso", "award_decade", "award_decade_label",
]

DATA_DICTIONARY_NOTES = {
    "laureate_prize_id": "Unique id for one laureate-prize record; the row grain of this file.",
    "laureate_id": "Nobel API id for the person or organization; repeats for multi-prize laureates.",
    "prize_id": "Nobel API id for the specific prize (year + category).",
    "laureate_type": "individual or organization.",
    "laureate_name": "Display name (person's known name, or organization name).",
    "full_name": "Full given/family name; empty for organizations.",
    "known_name": "Commonly used short name; empty for organizations.",
    "organization_name": "Organization's full name; empty for individuals.",
    "gender": "Reported gender; empty for organizations.",
    "birth_date": "Birth date as recorded by the Nobel API (may be partial, e.g. year only).",
    "birth_year": "Birth year only, as a clean integer (empty for organizations).",
    "birth_city": "Birth city as recorded by the Nobel API.",
    "birth_country_current": "Birth country using today's country names/borders.",
    "death_date": "Death date as recorded by the Nobel API; empty if living or unknown.",
    "death_city": "Death city as recorded by the Nobel API.",
    "death_country_current": "Death country using today's country names/borders.",
    "award_year": "Year the prize was awarded.",
    "date_awarded": "Date the prize was announced/awarded, where recorded.",
    "category": "Prize category: Physics, Chemistry, Physiology or Medicine, Literature, Peace, Economic Sciences.",
    "prize_status": "Status of the prize record as published by the Nobel API.",
    "prize_motivation": "The official motivation text for the award.",
    "prize_share": "Share of the prize awarded to this laureate, as a fraction string (e.g. 1/2).",
    "prize_share_numeric": "prize_share converted to a number (1, 0.5, 0.333..., or 0.25).",
    "prize_amount": "Prize amount in the currency/units reported for that year, where available.",
    "prize_amount_adjusted": "Prize amount adjusted for comparison across years, where available.",
    "laureate_prize_count": "How many Nobel prizes this laureate has won in total.",
    "is_multiple_prize_laureate": "True if this laureate has won more than one Nobel prize.",
    "country_current": "Country attributed to this laureate using today's borders (birth or founding country).",
    "country_current_standardized": "country_current after name standardization for matching.",
    "country_iso3": "ISO 3166-1 alpha-3 code for country_current_standardized, where matched.",
    "country_mapping_status": "How country_current_standardized was resolved (direct, historical mapping, fuzzy match, unresolved).",
    "country_missing_reason": "Why country_current is missing, when it is.",
    "population": "World Bank population for country_current_standardized in award_year, where matched.",
    "wb_country_name": "Matching World Bank country name, where population matched.",
    "population_merge_status": "matched, or a specific reason the population lookup did not match.",
    "unmatched_reason": "Human-readable reason for an unmatched population_merge_status; empty when matched.",
    "age_at_award": "Laureate's age in the award year (individuals only; empty for organizations).",
    "age_status": "exact, approximate, or not_applicable (organizations), describing age_at_award's precision.",
    "birth_date_iso": "birth_date normalized to ISO 8601 (YYYY, YYYY-MM, or YYYY-MM-DD), where parseable.",
    "death_date_iso": "death_date normalized to ISO 8601, where parseable.",
    "award_decade": "The decade of award_year as an integer (e.g. 2000 for 2001-2010... per Person 5's binning).",
    "award_decade_label": "Human-readable label for award_decade (e.g. '2000s').",
}


def build_final_dataset(
    integrated_input: Path | None = None,
    transformed_input: Path | None = None,
) -> pd.DataFrame:
    """Merge Person 2's integrated dataset with Person 5's age/date fields into one published table."""
    config = load_config()
    p2_out = config.get("person2_outputs", {})
    integrated_path = integrated_input or (ROOT / p2_out.get("integrated_csv", "data/interim/integrated_dataset.csv"))
    transformed_path = transformed_input or (ROOT / "person5/outputs/nobel_transformed.csv")

    integrated = pd.read_csv(integrated_path, encoding="utf-8")
    transformed = pd.read_csv(transformed_path, dtype=str, encoding="utf-8")

    before_rows = len(integrated)
    final = integrated[INTEGRATED_COLUMNS].merge(
        transformed[TRANSFORMED_COLUMNS], on="laureate_prize_id", how="left", validate="one_to_one",
    )
    if len(final) != before_rows:
        raise ValueError(f"Row count changed while publishing: {before_rows} -> {len(final)}")
    return final


def build_data_dictionary(final_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in final_df.columns:
        series = final_df[col]
        rows.append({
            "column": col,
            "dtype": str(series.dtype),
            "nullable": bool(series.isna().any()),
            "description": DATA_DICTIONARY_NOTES.get(col, ""),
        })
    return pd.DataFrame(rows)


def publish_rejected_rows(rejected_input: Path | None = None, rejected_dir: Path | None = None) -> Path | None:
    """Copy Person 4's rejected_rows.csv into the project's data/rejected/ folder."""
    source = rejected_input or (ROOT / "person4/rejected_rows.csv")
    if not source.exists():
        return None
    out_dir = rejected_dir or (ROOT / "data/rejected")
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "rejected_rows.csv"
    shutil.copyfile(source, dest)
    return dest


def publish_cleaning_changelog(changelog_input: Path | None = None, reports_dir: Path | None = None) -> Path | None:
    """Copy Person 4's cleaning_changelog.csv into reports/, where the submission skeleton expects it."""
    source = changelog_input or (ROOT / "person4/cleaning_changelog.csv")
    if not source.exists():
        return None
    out_dir = reports_dir or (ROOT / "reports")
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "cleaning_changelog.csv"
    shutil.copyfile(source, dest)
    return dest


def run_publish(
    integrated_input: Path | None = None,
    transformed_input: Path | None = None,
    output_dir: Path | None = None,
) -> dict[str, Path]:
    config = load_config()
    logger = configure_utc_logger(ROOT / config["paths"]["log"], name="person6.publish")

    out_dir = output_dir or (ROOT / "data/final")
    out_dir.mkdir(parents=True, exist_ok=True)

    final_df = build_final_dataset(integrated_input, transformed_input)
    final_path = out_dir / "nobel_final.csv"
    final_df.to_csv(final_path, index=False, encoding="utf-8")

    dictionary_df = build_data_dictionary(final_df)
    dictionary_path = out_dir / "data_dictionary.csv"
    dictionary_df.to_csv(dictionary_path, index=False, encoding="utf-8")

    rejected_path = publish_rejected_rows()
    changelog_path = publish_cleaning_changelog()

    logger.info(
        "Publish complete: rows=%d columns=%d rejected_rows=%s cleaning_changelog=%s",
        len(final_df), len(final_df.columns), rejected_path, changelog_path,
    )
    return {
        "final": final_path,
        "data_dictionary": dictionary_path,
        "rejected": rejected_path,
        "cleaning_changelog": changelog_path,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integrated-input", type=Path, default=None)
    parser.add_argument("--transformed-input", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    paths = run_publish(args.integrated_input, args.transformed_input, args.output_dir)
    print(f"Published: {paths['final']} and {paths['data_dictionary']}")
    if paths["rejected"]:
        print(f"Rejected rows filed under: {paths['rejected']}")
    if paths["cleaning_changelog"]:
        print(f"Cleaning changelog filed under: {paths['cleaning_changelog']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
