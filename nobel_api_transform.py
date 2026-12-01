"""Transform nested Nobel Prize API v2.1 JSON into one-row-per-laureate-prize CSV."""
from __future__ import annotations

import argparse
import json
import re
from fractions import Fraction
from pathlib import Path
from typing import Any

import pandas as pd

from .api_fetch import configure_utc_logger, load_cached_nobel_snapshot, load_config

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_PORTIONS = {"1", "1/2", "1/3", "1/4"}
PRIZE_HREF_RE = re.compile(r"/nobelPrize/([^/]+)/(\d{4})/?$")


def _nested_get(obj: Any, *keys: str) -> Any:
    """Safely traverse nested dicts without fabricating missing values."""
    current = obj
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
        if current is None:
            return None
    return current


def _clean_text(value: Any) -> str | None:
    """Normalize empty/whitespace strings to None while preserving real values."""
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def classify_laureate_type(record: dict[str, Any]) -> str:
    """Classify a Nobel API laureate record as 'organization' or 'individual'."""
    if _clean_text(_nested_get(record, "orgName", "en")) or "orgName" in record:
        return "organization"
    if _clean_text(_nested_get(record, "fullName", "en")) or _clean_text(_nested_get(record, "knownName", "en")) or _clean_text(record.get("gender")):
        return "individual"
    raise ValueError(f"Unable to classify laureate_type for record id={record.get('id')}")


def extract_prize_identifiers(prize: dict[str, Any], laureate_id: str) -> tuple[str | None, str | None, str]:
    """Extract category_code, prize_id, and unique laureate_prize_id from a prize dict."""
    category_code: str | None = None
    prize_id: str | None = None
    for link in prize.get("links") or []:
        if isinstance(link, dict) and link.get("rel") == "nobelPrize":
            href = _clean_text(link.get("href"))
            if href:
                match = PRIZE_HREF_RE.search(href)
                if match:
                    category_code = match.group(1)
                    prize_id = f"{category_code}_{match.group(2)}"
                    break

    if prize_id is None:
        award_year = _clean_text(prize.get("awardYear")) or "unknown"
        category_en = (_clean_text(_nested_get(prize, "category", "en")) or "unknown").lower()
        slug = re.sub(r"[^a-z0-9]+", "_", category_en).strip("_")
        category_code = category_code or slug[:3]
        prize_id = f"{category_code}_{award_year}"

    laureate_prize_id = f"{laureate_id}_{prize_id}"
    return category_code, prize_id, laureate_prize_id


def parse_portion_numeric(portion: str | None) -> float | None:
    """Convert Nobel portion fraction string (e.g. '1/3') to float."""
    if not portion:
        return None
    try:
        return float(Fraction(portion))
    except (ValueError, ZeroDivisionError):
        return None


def _join_unique(values: list[str | None]) -> str | None:
    cleaned: list[str] = []
    seen: set[str] = set()
    for val in values:
        text = _clean_text(val)
        if text and text not in seen:
            seen.add(text)
            cleaned.append(text)
    return "; ".join(cleaned) if cleaned else None


def transform_laureates_to_dataframe(laureates: list[dict[str, Any]]) -> pd.DataFrame:
    """Unpack nested Nobel API laureates into a DataFrame at one-row-per-laureate-prize grain."""
    rows: list[dict[str, Any]] = []

    for laureate in laureates:
        laureate_id = _clean_text(laureate.get("id"))
        if not laureate_id:
            raise ValueError("Laureate record missing required 'id'")

        laureate_type = classify_laureate_type(laureate)
        prizes = laureate.get("nobelPrizes")
        if not isinstance(prizes, list) or not prizes:
            raise ValueError(f"Laureate id={laureate_id} has no nobelPrizes list")

        full_name = _clean_text(_nested_get(laureate, "fullName", "en")) if laureate_type == "individual" else None
        known_name = _clean_text(_nested_get(laureate, "knownName", "en")) if laureate_type == "individual" else None
        organization_name = _clean_text(_nested_get(laureate, "orgName", "en")) if laureate_type == "organization" else None
        laureate_name = full_name or known_name or organization_name
        acronym = _clean_text(laureate.get("acronym"))
        gender = _clean_text(laureate.get("gender")) if laureate_type == "individual" else None

        birth_date = _clean_text(_nested_get(laureate, "birth", "date"))
        birth_year_raw = _clean_text(_nested_get(laureate, "birth", "year"))
        birth_year = int(birth_year_raw) if birth_year_raw and birth_year_raw.isdigit() else None
        birth_city = _clean_text(_nested_get(laureate, "birth", "place", "city", "en"))
        birth_city_current = _clean_text(_nested_get(laureate, "birth", "place", "cityNow", "en"))
        birth_country_historical = _clean_text(_nested_get(laureate, "birth", "place", "country", "en"))
        birth_country_current = _clean_text(_nested_get(laureate, "birth", "place", "countryNow", "en"))

        founded_date = _clean_text(_nested_get(laureate, "founded", "date")) if laureate_type == "organization" else None
        founded_city = _clean_text(_nested_get(laureate, "founded", "place", "city", "en")) if laureate_type == "organization" else None
        founded_country_historical = (
            _clean_text(_nested_get(laureate, "founded", "place", "country", "en"))
            or _clean_text(_nested_get(laureate, "foundedCountry", "en"))
        ) if laureate_type == "organization" else None
        founded_country_current = (
            _clean_text(_nested_get(laureate, "founded", "place", "countryNow", "en"))
            or _clean_text(_nested_get(laureate, "foundedCountryNow", "en"))
        ) if laureate_type == "organization" else None

        country_historical = birth_country_historical if laureate_type == "individual" else founded_country_historical
        country_current = birth_country_current if laureate_type == "individual" else founded_country_current

        death_date = _clean_text(_nested_get(laureate, "death", "date"))
        death_city = _clean_text(_nested_get(laureate, "death", "place", "city", "en"))
        death_country = _clean_text(_nested_get(laureate, "death", "place", "country", "en"))
        death_country_current = _clean_text(_nested_get(laureate, "death", "place", "countryNow", "en"))

        wikidata_id = _clean_text(_nested_get(laureate, "wikidata", "id"))
        wikipedia_slug = _clean_text(_nested_get(laureate, "wikipedia", "slug"))
        laureate_prize_count = len(prizes)

        for prize in prizes:
            category_code, prize_id, laureate_prize_id = extract_prize_identifiers(prize, laureate_id)
            award_year_raw = _clean_text(prize.get("awardYear"))
            award_year = int(award_year_raw) if award_year_raw and award_year_raw.isdigit() else None
            portion = _clean_text(prize.get("portion"))
            affiliations = prize.get("affiliations") or []

            rows.append({
                "laureate_prize_id": laureate_prize_id,
                "laureate_id": laureate_id,
                "prize_id": prize_id,
                "laureate_type": laureate_type,
                "laureate_name": laureate_name,
                "full_name": full_name,
                "known_name": known_name,
                "organization_name": organization_name,
                "acronym": acronym,
                "gender": gender,
                "birth_date": birth_date,
                "birth_year": birth_year,
                "birth_city": birth_city,
                "birth_city_current": birth_city_current,
                "birth_country": birth_country_historical,
                "birth_country_historical": birth_country_historical,
                "birth_country_current": birth_country_current,
                "founded_date": founded_date,
                "founded_city": founded_city,
                "founded_country_historical": founded_country_historical,
                "founded_country_current": founded_country_current,
                "country_historical": country_historical,
                "country_current": country_current,
                "death_date": death_date,
                "death_city": death_city,
                "death_country": death_country,
                "death_country_current": death_country_current,
                "award_year": award_year,
                "date_awarded": _clean_text(prize.get("dateAwarded")),
                "category": _clean_text(_nested_get(prize, "category", "en")),
                "category_code": category_code,
                "prize_status": _clean_text(prize.get("prizeStatus")),
                "prize_motivation": _clean_text(_nested_get(prize, "motivation", "en")),
                "prize_top_motivation": _clean_text(_nested_get(prize, "topMotivation", "en")),
                "prize_share": portion,
                "prize_share_numeric": parse_portion_numeric(portion),
                "prize_amount": prize.get("prizeAmount"),
                "prize_amount_adjusted": prize.get("prizeAmountAdjusted"),
                "sort_order": _clean_text(prize.get("sortOrder")),
                "laureate_prize_count": laureate_prize_count,
                "is_multiple_prize_laureate": laureate_prize_count > 1,
                "affiliation_names": _join_unique([_nested_get(aff, "name", "en") for aff in affiliations if isinstance(aff, dict)]),
                "affiliation_countries_current": _join_unique([_nested_get(aff, "countryNow", "en") for aff in affiliations if isinstance(aff, dict)]),
                "wikidata_id": wikidata_id,
                "wikipedia_slug": wikipedia_slug,
            })

    frame = pd.DataFrame(rows)
    if not frame.empty:
        frame["award_year"] = pd.to_numeric(frame["award_year"], errors="coerce").astype("Int64")
        frame["birth_year"] = pd.to_numeric(frame["birth_year"], errors="coerce").astype("Int64")
        frame["prize_amount"] = pd.to_numeric(frame["prize_amount"], errors="coerce").astype("Int64")
        frame["prize_amount_adjusted"] = pd.to_numeric(frame["prize_amount_adjusted"], errors="coerce").astype("Int64")
    return frame


def validate_transformed_nobel(frame: pd.DataFrame, expected_prize_count: int | None = None) -> dict[str, bool]:
    """Run Phase 9 transformation validation checks on the unpacked DataFrame."""
    if frame.empty:
        return {
            "non_empty": False,
            "unique_laureate_prize_id": False,
            "row_count_matches_prizes": False,
            "laureate_ids_present": False,
            "valid_laureate_types": False,
            "organizations_have_no_gender": False,
            "individuals_have_full_name": False,
            "category_and_year_present": False,
            "valid_prize_shares": False,
        }

    orgs = frame[frame["laureate_type"] == "organization"]
    inds = frame[frame["laureate_type"] == "individual"]
    portions_valid = frame["prize_share"].dropna().isin(ALLOWED_PORTIONS).all() and frame["prize_share"].notna().all()

    return {
        "non_empty": len(frame) > 0,
        "unique_laureate_prize_id": bool(frame["laureate_prize_id"].is_unique),
        "row_count_matches_prizes": True if expected_prize_count is None else len(frame) == expected_prize_count,
        "laureate_ids_present": bool(frame["laureate_id"].notna().all()),
        "valid_laureate_types": bool(frame["laureate_type"].isin({"individual", "organization"}).all()),
        "organizations_have_no_gender": bool(orgs["gender"].isna().all()) if not orgs.empty else True,
        "individuals_have_full_name": bool(inds["full_name"].notna().all()) if not inds.empty else True,
        "category_and_year_present": bool(frame["category"].notna().all() and frame["award_year"].notna().all()),
        "valid_prize_shares": bool(portions_valid),
    }


def load_raw_laureates(
    raw_dir: Path | None = None,
    combined_json_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Load laureates from combined_raw JSON if supplied, otherwise verified cached pages."""
    if combined_json_path is not None and combined_json_path.exists():
        payload = json.loads(combined_json_path.read_text(encoding="utf-8"))
        laureates = payload.get("laureates")
        if not isinstance(laureates, list):
            raise ValueError(f"Invalid combined raw JSON structure in {combined_json_path}")
        return laureates

    target_raw = raw_dir or (ROOT / "data/raw")
    _, cached_pages, _ = load_cached_nobel_snapshot(target_raw)
    return [record for _, _, page in cached_pages for record in page["laureates"]]


def run_transformation(
    config_path: Path | None = None,
    input_json: Path | None = None,
    output_csv: Path | None = None,
) -> tuple[pd.DataFrame, dict[str, bool]]:
    """Transform Nobel API JSON data into data/interim/nobel_api_extracted.csv."""
    config = load_config(config_path)
    paths = config["paths"]
    p2_out = config.get("person2_outputs", {})

    raw_dir = ROOT / paths["raw"]
    combined_default = ROOT / p2_out.get("combined_raw_json", "data/interim/nobel_api_combined_raw.json")
    out_path = output_csv or (ROOT / p2_out.get("nobel_extracted_csv", "data/interim/nobel_api_extracted.csv"))
    logger = configure_utc_logger(ROOT / paths["log"], name="person2.transform")

    source_json = input_json if input_json is not None else (combined_default if combined_default.exists() else None)
    laureates = load_raw_laureates(raw_dir=raw_dir, combined_json_path=source_json)
    expected_prizes = sum(len(item.get("nobelPrizes") or []) for item in laureates)

    df = transform_laureates_to_dataframe(laureates)
    checks = validate_transformed_nobel(df, expected_prize_count=expected_prizes)
    if not all(checks.values()):
        failed = [name for name, passed in checks.items() if not passed]
        logger.error("Nobel transformation validation failed: %s", failed)
        raise ValueError(f"Transformation validation failed: {failed}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")

    multi_count = df.loc[df["is_multiple_prize_laureate"], "laureate_id"].nunique()
    org_rows = int((df["laureate_type"] == "organization").sum())
    ind_rows = int((df["laureate_type"] == "individual").sum())
    logger.info(
        "Nobel API transformation complete: rows=%d individuals=%d organizations=%d multi_prize_laureates=%d out=%s",
        len(df),
        ind_rows,
        org_rows,
        multi_count,
        out_path,
    )
    return df, checks


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Transform Nobel Prize API v2.1 JSON into laureate-prize CSV.")
    parser.add_argument("--config", type=Path, default=None, help="Path to config.yaml.")
    parser.add_argument("--input-json", type=Path, default=None, help="Optional combined raw JSON input path.")
    parser.add_argument("--output-csv", type=Path, default=None, help="Optional output CSV path.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    df, checks = run_transformation(
        config_path=args.config,
        input_json=args.input_json,
        output_csv=args.output_csv,
    )
    print(
        f"Nobel API transformation complete: rows={len(df)}, "
        f"unique_laureates={df['laureate_id'].nunique()}, "
        f"validation_passed={all(checks.values())}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
