"""Integrate Nobel Prize laureate-prize data with World Bank population and Wikipedia country counts."""
from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from .api_fetch import configure_utc_logger, load_config, utc_now_iso
from .file_readers import read_population_csv, read_wikipedia_summary
from .raw_snapshots import verify_manifest

ROOT = Path(__file__).resolve().parents[1]


def normalize_country_key(name: Any) -> str | None:
    """Normalize whitespace and casing for deterministic country key comparisons."""
    if name is None or pd.isna(name):
        return None
    text = re.sub(r"\s+", " ", str(name)).strip()
    if not text:
        return None
    return text.casefold()


@dataclass
class SourceMetadata:
    """Metadata describing an input source loaded into integration."""

    source_name: str
    input_file: str
    provenance_status: str
    rows: int
    columns: int
    key_fields: list[str]
    notes: str = ""


@dataclass
class IntegrationResult:
    """Container for integration outputs, metrics, and validation results."""

    integrated_df: pd.DataFrame
    unmatched_df: pd.DataFrame
    country_comparison_df: pd.DataFrame
    sources: list[SourceMetadata] = field(default_factory=list)
    merge_stats: dict[str, Any] = field(default_factory=dict)
    quality_issues: dict[str, Any] = field(default_factory=dict)
    validation_checks: dict[str, bool] = field(default_factory=dict)
    generated_at_utc: str = field(default_factory=utc_now_iso)


def load_nobel_input(
    config: dict[str, Any],
    nobel_input: Path | None = None,
) -> tuple[pd.DataFrame, SourceMetadata]:
    """Load Person 4's cleaned Nobel data if available, otherwise Person 2's extracted CSV."""
    p2_out = config.get("person2_outputs", {})
    teammate = config.get("teammate_inputs", {})

    cleaned_path = ROOT / teammate.get("nobel_cleaned_csv", "data/interim/nobel_cleaned.csv")
    extracted_path = ROOT / p2_out.get("nobel_extracted_csv", "data/interim/nobel_api_extracted.csv")

    if nobel_input is not None:
        target = nobel_input
        status = "explicit_input"
    elif cleaned_path.exists():
        target = cleaned_path
        status = "person4_cleaned_input"
    elif extracted_path.exists():
        target = extracted_path
        status = "person2_extracted_input (waiting for Person 4 nobel_cleaned.csv)"
    else:
        raise FileNotFoundError(
            f"Neither {cleaned_path} nor {extracted_path} exists. Run `python -m src.nobel_api_transform` first."
        )

    df = pd.read_csv(target, encoding="utf-8")
    if "laureate_id" in df.columns:
        df["laureate_id"] = df["laureate_id"].astype(str)
    if "award_year" in df.columns:
        df["award_year"] = pd.to_numeric(df["award_year"], errors="coerce").astype("Int64")

    rel = target.relative_to(ROOT).as_posix() if target.is_relative_to(ROOT) else str(target)
    meta = SourceMetadata(
        source_name="Nobel Prize Laureates (Prize Grain)",
        input_file=rel,
        provenance_status=status,
        rows=len(df),
        columns=len(df.columns),
        key_fields=["laureate_id", "laureate_prize_id", "country_current", "award_year"],
        notes="One row per laureate-prize record.",
    )
    return df, meta


def load_country_mapping(
    config: dict[str, Any],
    mapping_input: Path | None = None,
) -> tuple[pd.DataFrame | None, SourceMetadata]:
    """Load Person 4's reviewed historical/standard country mapping table when supplied."""
    teammate = config.get("teammate_inputs", {})
    default_path = ROOT / teammate.get("historical_country_mapping_csv", "data/interim/historical_country_mapping.csv")
    target = mapping_input if mapping_input is not None else default_path

    if target is None or not target.exists():
        rel = target.relative_to(ROOT).as_posix() if target and target.is_relative_to(ROOT) else str(target)
        return None, SourceMetadata(
            source_name="Historical Country Mapping",
            input_file=rel,
            provenance_status="pending_person4_input",
            rows=0,
            columns=0,
            key_fields=["source_country", "standard_country"],
            notes="Waiting for Person 4 reviewed historical_country_mapping.csv; using Nobel API countryNow without fabricating mappings.",
        )

    df = pd.read_csv(target, encoding="utf-8")
    rel = target.relative_to(ROOT).as_posix() if target.is_relative_to(ROOT) else str(target)
    return df, SourceMetadata(
        source_name="Historical Country Mapping",
        input_file=rel,
        provenance_status="person4_supplied",
        rows=len(df),
        columns=len(df.columns),
        key_fields=list(df.columns[:4]),
        notes="Reviewed country standardization mapping supplied by Person 4.",
    )


def load_world_bank_long_from_raw(raw_dir: Path, skiprows: int = 4) -> tuple[pd.DataFrame, str, int]:
    """Adapter that reshapes Person 1's verified raw World Bank CSV into long format."""
    manifest = verify_manifest(raw_dir)
    wb_rows = [row for row in manifest if row["source_name"] == "world_bank"]
    if not wb_rows:
        raise FileNotFoundError(f"No World Bank snapshot found in {raw_dir}")

    latest = max(row["snapshot_id"] for row in wb_rows)
    selected = [row for row in wb_rows if row["snapshot_id"] == latest]
    data_entry, = [r for r in selected if re.search(r"^API_SP\.POP\.TOTL.*\.csv$", Path(r["file"]).name, re.I)]
    meta_entry_list = [r for r in selected if re.search(r"^Metadata_Country_.*\.csv$", Path(r["file"]).name, re.I)]

    wb_wide = read_population_csv((raw_dir / data_entry["file"]).read_bytes(), skiprows=skiprows)
    wb_wide = wb_wide.loc[:, [c for c in wb_wide.columns if not str(c).startswith("Unnamed:")]]

    aggregates_removed = 0
    if meta_entry_list:
        wb_meta = pd.read_csv(raw_dir / meta_entry_list[0]["file"], encoding="utf-8-sig")
        non_agg_mask = wb_meta["Region"].notna() & (wb_meta["Region"].astype(str).str.strip() != "")
        non_agg_codes = set(wb_meta.loc[non_agg_mask, "Country Code"].astype(str))
        before = len(wb_wide)
        wb_wide = wb_wide[wb_wide["Country Code"].astype(str).isin(non_agg_codes)].copy()
        aggregates_removed = before - len(wb_wide)

    year_cols = [c for c in wb_wide.columns if re.fullmatch(r"\d{4}", str(c))]
    long_df = wb_wide.melt(
        id_vars=["Country Name", "Country Code"],
        value_vars=year_cols,
        var_name="year",
        value_name="population",
    )
    long_df = long_df.rename(columns={"Country Name": "country", "Country Code": "country_code"})
    long_df["year"] = pd.to_numeric(long_df["year"], errors="coerce").astype("Int64")
    long_df["population"] = pd.to_numeric(long_df["population"], errors="coerce")
    return long_df, data_entry["file"], aggregates_removed


def load_population_input(
    config: dict[str, Any],
    population_input: Path | None = None,
) -> tuple[pd.DataFrame, SourceMetadata]:
    """Load Person 5's long-format World Bank population CSV or fall back to raw adapter."""
    teammate = config.get("teammate_inputs", {})
    p5_path = ROOT / teammate.get("population_long_csv", "data/interim/population_long.csv")

    if population_input is not None:
        df = pd.read_csv(population_input, encoding="utf-8")
        rel = population_input.relative_to(ROOT).as_posix() if population_input.is_relative_to(ROOT) else str(population_input)
        status = "explicit_input"
        notes = "Explicitly supplied population long CSV."
    elif p5_path.exists():
        df = pd.read_csv(p5_path, encoding="utf-8")
        rel = p5_path.relative_to(ROOT).as_posix()
        status = "person5_population_long"
        notes = "Long-format World Bank population supplied by Person 5."
    else:
        raw_dir = ROOT / config["paths"]["raw"]
        skiprows = int(config.get("world_bank_metadata_lines", 4))
        df, raw_rel, agg_removed = load_world_bank_long_from_raw(raw_dir, skiprows=skiprows)
        rel = f"data/raw/{raw_rel}"
        status = "interim_adapter_from_person1_raw (waiting for Person 5 population_long.csv)"
        notes = f"Reshaped wide->long in memory; filtered {agg_removed} regional/income aggregates via Metadata_Country."

    rename_map: dict[str, str] = {}
    for col in df.columns:
        low = col.strip().lower()
        if low in {"country", "country_name", "country name"} and "country" not in df.columns:
            rename_map[col] = "country"
        elif low in {"country_code", "country code", "iso3"} and "country_code" not in df.columns:
            rename_map[col] = "country_code"
        elif low == "year" and "year" not in df.columns:
            rename_map[col] = "year"
        elif low in {"population", "pop", "value"} and "population" not in df.columns:
            rename_map[col] = "population"
    if rename_map:
        df = df.rename(columns=rename_map)

    required = {"country", "year", "population"}
    if not required.issubset(df.columns):
        raise ValueError(f"Population dataset missing required columns {required}; found {list(df.columns)}")

    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df["population"] = pd.to_numeric(df["population"], errors="coerce")

    meta = SourceMetadata(
        source_name="World Bank Population (SP.POP.TOTL)",
        input_file=rel,
        provenance_status=status,
        rows=len(df),
        columns=len(df.columns),
        key_fields=["country", "year", "population"],
        notes=notes,
    )
    return df, meta


def parse_wikipedia_count_cell(raw_val: Any) -> tuple[int | None, str, bool, bool]:
    """Extract primary integer count from Wikipedia display text without fabricating values."""
    text = "" if raw_val is None or pd.isna(raw_val) else str(raw_val).strip()
    has_footnote = "[" in text
    cleaned = re.sub(r"\[[^\]]*\]", "", text).strip()
    is_range = bool(re.search(r"\d+\s*[-–]\s*\d+", cleaned))
    match = re.search(r"(\d[\d,]*)", cleaned)
    count = int(match.group(1).replace(",", "")) if match else None
    return count, text, has_footnote, is_range


def load_wikipedia_input(
    config: dict[str, Any],
    wikipedia_input: Path | None = None,
) -> tuple[pd.DataFrame, SourceMetadata]:
    """Load Person 3's cleaned Wikipedia country counts CSV or fall back to cached HTML adapter."""
    teammate = config.get("teammate_inputs", {})
    p3_path = ROOT / teammate.get("wikipedia_counts_csv", "data/interim/wikipedia_country_counts.csv")
    p3_raw_alt = ROOT / "data/interim/wikipedia_country_counts_raw.csv"

    if wikipedia_input is not None:
        df = pd.read_csv(wikipedia_input, encoding="utf-8")
        rel = wikipedia_input.relative_to(ROOT).as_posix() if wikipedia_input.is_relative_to(ROOT) else str(wikipedia_input)
        status = "explicit_input"
        notes = "Explicitly supplied Wikipedia country counts CSV."
    elif p3_path.exists() or p3_raw_alt.exists():
        chosen = p3_path if p3_path.exists() else p3_raw_alt
        df = pd.read_csv(chosen, encoding="utf-8")
        rel = chosen.relative_to(ROOT).as_posix()
        status = "person3_wikipedia_counts"
        notes = "Scraped & cleaned Wikipedia country table supplied by Person 3."
    else:
        raw_dir = ROOT / config["paths"]["raw"]
        manifest = verify_manifest(raw_dir)
        wiki_rows = [row for row in manifest if row["source_name"] == "wikipedia"]
        if not wiki_rows:
            raise FileNotFoundError("No cached Wikipedia snapshot found")
        latest = max(row["snapshot_id"] for row in wiki_rows)
        html_entry, = [r for r in wiki_rows if r["snapshot_id"] == latest and r["file"].endswith(".html")]
        raw_df = read_wikipedia_summary((raw_dir / html_entry["file"]).read_bytes())
        parsed = [parse_wikipedia_count_cell(v) for v in raw_df["count_as_displayed"]]
        df = pd.DataFrame({
            "country": raw_df["country_as_displayed"].astype(str).str.strip(),
            "wikipedia_count": [p[0] for p in parsed],
            "wikipedia_count_raw": [p[1] for p in parsed],
            "has_footnote": [p[2] for p in parsed],
            "is_range": [p[3] for p in parsed],
        })
        rel = f"data/raw/{html_entry['file']}"
        status = "interim_adapter_from_person1_raw (waiting for Person 3 wikipedia_country_counts.csv)"
        notes = "Parsed from cached HTML via Person 1 read_wikipedia_summary; preserves footnotes/ranges transparently."

    rename_map: dict[str, str] = {}
    for col in df.columns:
        low = col.strip().lower()
        if low in {"country", "country_name", "country_clean", "country_as_displayed"} and "country" not in df.columns:
            rename_map[col] = "country"
        elif low in {"wikipedia_count", "count", "laureate_count", "count_clean"} and "wikipedia_count" not in df.columns:
            rename_map[col] = "wikipedia_count"
        elif low in {"count_as_displayed", "raw_count"} and "wikipedia_count_raw" not in df.columns:
            rename_map[col] = "wikipedia_count_raw"
    if rename_map:
        df = df.rename(columns=rename_map)

    if "wikipedia_count_raw" not in df.columns:
        raw_counts_path = ROOT / "data" / "interim" / "wikipedia_country_counts_raw.csv"
        if raw_counts_path.exists():
            raw_tbl = pd.read_csv(raw_counts_path, encoding="utf-8")
            if len(raw_tbl.columns) >= 2:
                raw_country_col, raw_val_col = raw_tbl.columns[0], raw_tbl.columns[1]
                raw_map = {
                    re.sub(r"\[[^\]]+\]", "", str(c)).strip().casefold(): str(v).strip()
                    for c, v in zip(raw_tbl[raw_country_col], raw_tbl[raw_val_col])
                    if pd.notna(c)
                }
                df["wikipedia_count_raw"] = df["country"].map(
                    lambda c: raw_map.get(re.sub(r"\[[^\]]+\]", "", str(c)).strip().casefold(), "")
                )
        if "wikipedia_count_raw" not in df.columns:
            df["wikipedia_count_raw"] = df["wikipedia_count"].astype(str)
        else:
            empty_mask = df["wikipedia_count_raw"].astype(str).str.strip() == ""
            df.loc[empty_mask, "wikipedia_count_raw"] = df.loc[empty_mask, "wikipedia_count"].astype(str)
    if "wikipedia_count" in df.columns:
        df["wikipedia_count"] = pd.to_numeric(df["wikipedia_count"], errors="coerce").astype("Int64")

    meta = SourceMetadata(
        source_name="Wikipedia Nobel Laureates by Country",
        input_file=rel,
        provenance_status=status,
        rows=len(df),
        columns=len(df.columns),
        key_fields=["country", "wikipedia_count"],
        notes=notes,
    )
    return df, meta


def apply_country_mapping(
    df: pd.DataFrame,
    source_col: str,
    mapping_df: pd.DataFrame | None,
    target_col_name: str = "standardized_country",
) -> pd.DataFrame:
    """Apply Person 4's country mapping table if present; otherwise preserve cleaned source_col."""
    out = df.copy()
    if source_col not in out.columns:
        out[target_col_name] = pd.Series([None] * len(out), index=out.index, dtype="object")
        return out

    base_series = out[source_col].where(out[source_col].notna(), None)
    base_series = base_series.map(
        lambda v: re.sub(r"\s+", " ", str(v)).strip() if not pd.isna(v) and str(v).strip() else None
    )

    if mapping_df is None or mapping_df.empty:
        out[target_col_name] = base_series
        return out

    src_candidates = [c for c in ("raw_country", "historical_country", "source_country", "country_raw", "country") if c in mapping_df.columns]
    dst_candidates = [c for c in ("standard_country", "current_country", "standardized_country", "world_bank_country", "mapped_country") if c in mapping_df.columns]
    if not src_candidates or not dst_candidates:
        out[target_col_name] = base_series
        return out

    src_key_col, dst_val_col = src_candidates[0], dst_candidates[0]
    lookup: dict[str, str] = {}
    for _, row in mapping_df.iterrows():
        k = normalize_country_key(row[src_key_col])
        v = row[dst_val_col]
        if k and pd.notna(v) and str(v).strip():
            lookup[k] = re.sub(r"\s+", " ", str(v)).strip()

    out[target_col_name] = base_series.map(lambda v: lookup.get(normalize_country_key(v) or "", v) if v is not None else None)
    return out


def detect_duplicate_population_keys(pop_df: pd.DataFrame) -> pd.DataFrame:
    """Return duplicate rows in population DataFrame keyed by normalized (country, year)."""
    work = pop_df.copy()
    work["_country_key"] = work["country"].map(normalize_country_key)
    dup_mask = work.duplicated(subset=["_country_key", "year"], keep=False) & work["_country_key"].notna() & work["year"].notna()
    return work.loc[dup_mask].drop(columns=["_country_key"]).copy()


def merge_nobel_with_population(
    nobel_df: pd.DataFrame,
    pop_df: pd.DataFrame,
    mapping_df: pd.DataFrame | None = None,
    strict_duplicates: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any], dict[str, Any]]:
    """Left-join Nobel laureate-prize rows with World Bank population on (country, year)."""
    nobel = nobel_df.copy()
    if "country_current" not in nobel.columns:
        if "birth_country_current" in nobel.columns:
            nobel["country_current"] = nobel["birth_country_current"]
        else:
            raise ValueError("Nobel DataFrame must contain 'country_current' or 'birth_country_current'")

    nobel = apply_country_mapping(nobel, "country_current", mapping_df, target_col_name="standardized_country")
    nobel["_country_key"] = nobel["standardized_country"].map(normalize_country_key)
    nobel["_year_key"] = pd.to_numeric(nobel["award_year"], errors="coerce").astype("Int64")

    pop = apply_country_mapping(pop_df, "country", mapping_df, target_col_name="wb_standardized_country")
    pop["_country_key"] = pop["wb_standardized_country"].map(normalize_country_key)
    pop["_year_key"] = pd.to_numeric(pop["year"], errors="coerce").astype("Int64")

    invalid_pop_years = int(pop["_year_key"].isna().sum())
    dup_pop = detect_duplicate_population_keys(pop.assign(country=pop["wb_standardized_country"]))
    duplicate_key_count = len(dup_pop)

    if duplicate_key_count > 0:
        if strict_duplicates:
            sample = dup_pop[["country", "year"]].head(5).to_dict(orient="records")
            raise ValueError(f"Duplicate population merge keys detected ({duplicate_key_count} rows): {sample}")
        pop = pop.sort_values(["_country_key", "_year_key", "population"], na_position="last")
        pop = pop.drop_duplicates(subset=["_country_key", "_year_key"], keep="first")

    pop_valid = pop.dropna(subset=["_country_key", "_year_key"]).copy()
    wb_countries = set(pop_valid["_country_key"].dropna())
    wb_years = pop_valid["_year_key"].dropna()
    wb_min_year = int(wb_years.min()) if not wb_years.empty else None
    wb_max_year = int(wb_years.max()) if not wb_years.empty else None

    pop_cols = ["_country_key", "_year_key", "country", "population"]
    if "country_code" in pop_valid.columns:
        pop_cols.append("country_code")
    pop_join = pop_valid[pop_cols].rename(
        columns={"country": "wb_country_name", "country_code": "wb_country_code"}
    )

    rows_before = len(nobel)
    merged = nobel.merge(
        pop_join,
        on=["_country_key", "_year_key"],
        how="left",
        validate="many_to_one",
        indicator="_merge_indicator",
    )
    rows_after = len(merged)

    if rows_after != rows_before:
        raise AssertionError(f"Unexpected row count change during left merge: {rows_before} -> {rows_after}")

    # Classify merge outcomes transparently without discarding any records
    statuses: list[str] = []
    reasons: list[str] = []
    in_wb_country_flags: list[bool] = []
    in_wb_year_flags: list[bool] = []

    ltype_series = merged["laureate_type"] if "laureate_type" in merged.columns else pd.Series(["individual"] * len(merged))
    for ckey, ykey, ind, pop_val, ltype, std_country in zip(
        merged["_country_key"],
        merged["_year_key"],
        merged["_merge_indicator"],
        merged["population"],
        ltype_series,
        merged["standardized_country"],
    ):
        country_known = ckey is not None and pd.notna(ckey) and ckey in wb_countries
        year_valid = pd.notna(ykey)
        year_in_range = bool(
            year_valid and wb_min_year is not None and wb_max_year is not None and wb_min_year <= int(ykey) <= wb_max_year
        )
        in_wb_country_flags.append(country_known)
        in_wb_year_flags.append(year_in_range)

        if ind == "both":
            if pd.notna(pop_val):
                statuses.append("matched")
                reasons.append("")
            else:
                statuses.append("matched_missing_population_value")
                reasons.append("World Bank row exists for (country, year) but population is null")
        else:
            if ckey is None or pd.isna(ckey):
                if ltype == "organization":
                    statuses.append("unmatched_organization_no_country")
                    reasons.append("Organization laureate has no country_current in API record")
                else:
                    statuses.append("unmatched_missing_country")
                    reasons.append("Individual laureate has no country_current in API record")
            elif not year_valid:
                statuses.append("unmatched_invalid_year")
                reasons.append("Invalid or missing award_year")
            elif not country_known and not year_in_range:
                statuses.append("unmatched_country_and_year_out_of_range")
                reasons.append(
                    f"Country '{std_country}' not in World Bank names AND year {int(ykey)} outside {wb_min_year}-{wb_max_year}"
                )
            elif not country_known:
                statuses.append("unmatched_country_mismatch")
                reasons.append(f"Country '{std_country}' not matched to World Bank Country Name")
            elif not year_in_range:
                statuses.append("unmatched_year_out_of_wb_range")
                reasons.append(f"Award year {int(ykey)} outside World Bank coverage ({wb_min_year}-{wb_max_year})")
            else:
                statuses.append("unmatched_missing_wb_row")
                reasons.append("No World Bank population row for (country, year)")

    merged["country_in_world_bank"] = in_wb_country_flags
    merged["year_in_wb_range"] = in_wb_year_flags
    merged["population_merge_status"] = statuses
    merged["unmatched_reason"] = reasons

    # Calculate unmatched World Bank population rows
    nobel_keys = nobel[["_country_key", "_year_key"]].dropna().drop_duplicates()
    pop_matched_check = pop_valid.merge(nobel_keys, on=["_country_key", "_year_key"], how="left", indicator=True)
    wb_matched_rows = int((pop_matched_check["_merge"] == "both").sum())
    wb_unmatched_rows = int((pop_matched_check["_merge"] == "left_only").sum())

    merged = merged.drop(columns=["_country_key", "_year_key", "_merge_indicator"])

    unmatched_df = merged[merged["population_merge_status"] != "matched"].copy()
    unmatched_df["requires_manual_review"] = unmatched_df["population_merge_status"].isin({
        "unmatched_country_mismatch",
        "unmatched_country_and_year_out_of_range",
        "unmatched_missing_country",
        "unmatched_organization_no_country",
        "unmatched_invalid_year",
        "matched_missing_population_value",
    })

    matched_count = int((merged["population_merge_status"] == "matched").sum())
    status_counts = merged["population_merge_status"].value_counts().to_dict()

    hist_diff_count = 0
    if "country_historical" in merged.columns and "country_current" in merged.columns:
        hist_diff_count = int(
            (
                merged["country_historical"].notna()
                & merged["country_current"].notna()
                & (merged["country_historical"] != merged["country_current"])
            ).sum()
        )

    unmatched_countries = sorted(
        merged.loc[~merged["country_in_world_bank"] & merged["standardized_country"].notna(), "standardized_country"]
        .unique()
        .tolist()
    )

    merge_stats = {
        "nobel_rows_before": rows_before,
        "nobel_rows_after": rows_after,
        "matched_count": matched_count,
        "unmatched_count": len(unmatched_df),
        "population_coverage_pct": round(100.0 * matched_count / rows_before, 2) if rows_before else 0.0,
        "wb_rows_total": len(pop_valid),
        "wb_rows_matched": wb_matched_rows,
        "wb_rows_unmatched": wb_unmatched_rows,
        "wb_year_min": wb_min_year,
        "wb_year_max": wb_max_year,
        "status_breakdown": status_counts,
    }
    quality_issues = {
        "missing_country_rows": int(merged["standardized_country"].isna().sum()),
        "organization_rows": int((merged["laureate_type"] == "organization").sum()) if "laureate_type" in merged.columns else 0,
        "organization_missing_country_rows": int(
            ((merged["laureate_type"] == "organization") & merged["standardized_country"].isna()).sum()
        ) if "laureate_type" in merged.columns else 0,
        "historical_differs_from_current_rows": hist_diff_count,
        "unmatched_country_names_in_wb": unmatched_countries,
        "invalid_nobel_years": int(merged["award_year"].isna().sum()),
        "invalid_population_years": invalid_pop_years,
        "duplicate_population_keys": duplicate_key_count,
        "missing_population_values_in_wb": int(pop_valid["population"].isna().sum()),
        "manual_review_rows": int(unmatched_df["requires_manual_review"].sum()),
    }
    return merged, unmatched_df, merge_stats, quality_issues


def compare_with_wikipedia(
    nobel_df: pd.DataFrame,
    wiki_df: pd.DataFrame,
    mapping_df: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Compare unique laureate counts and prize-row counts per country against Wikipedia."""
    nobel = apply_country_mapping(nobel_df, "country_current", mapping_df, target_col_name="standardized_country")
    nobel_with_country = nobel[nobel["standardized_country"].notna()].copy()
    nobel_with_country["_country_key"] = nobel_with_country["standardized_country"].map(normalize_country_key)

    our_agg = (
        nobel_with_country.groupby("_country_key", as_index=False)
        .agg(
            our_country_name=("standardized_country", "first"),
            our_unique_laureates=("laureate_id", "nunique"),
            our_prize_rows=("laureate_prize_id", "count") if "laureate_prize_id" in nobel_with_country.columns else ("laureate_id", "count"),
        )
    )

    wiki = apply_country_mapping(wiki_df, "country", mapping_df, target_col_name="wiki_standardized_country")
    wiki["_country_key"] = wiki["wiki_standardized_country"].map(normalize_country_key)
    wiki_agg = (
        wiki.groupby("_country_key", as_index=False)
        .agg(
            wikipedia_country_name=("country", "first"),
            wiki_standardized_country=("wiki_standardized_country", "first"),
            wikipedia_count=("wikipedia_count", "sum"),
            wikipedia_count_raw=("wikipedia_count_raw", lambda s: "; ".join(str(x) for x in s)),
        )
    )

    comp = our_agg.merge(wiki_agg, on="_country_key", how="outer", indicator=True)
    comp["country"] = comp["our_country_name"].fillna(comp["wiki_standardized_country"]).fillna(comp["wikipedia_country_name"])
    comp["our_unique_laureates"] = comp["our_unique_laureates"].fillna(0).astype(int)
    comp["our_prize_rows"] = comp["our_prize_rows"].fillna(0).astype(int)
    comp["wikipedia_count"] = pd.to_numeric(comp["wikipedia_count"], errors="coerce").astype("Int64")

    differences: list[int | None] = []
    prize_diffs: list[int | None] = []
    statuses: list[str] = []
    notes: list[str] = []

    for ind, ours, prizes, wcnt, wraw in zip(
        comp["_merge"],
        comp["our_unique_laureates"],
        comp["our_prize_rows"],
        comp["wikipedia_count"],
        comp["wikipedia_count_raw"],
    ):
        ours = int(ours)
        prizes = int(prizes)

        if ind == "left_only":
            differences.append(None)
            prize_diffs.append(None)
            statuses.append("only_in_our_data")
            notes.append("Present in Nobel API countryNow but absent/unmapped in Wikipedia summary")
        elif ind == "right_only":
            differences.append(None)
            prize_diffs.append(None)
            statuses.append("only_in_wikipedia")
            notes.append("Present in Wikipedia summary but absent/unmapped in Nobel API countryNow")
        elif pd.notna(wraw) and re.search(r"\d+\s*[–\-—]\s*\d+", str(wraw)):
            differences.append(None)
            prize_diffs.append(None)
            statuses.append("ambiguous_wikipedia_range")
            notes.append(f"Wikipedia displays an ambiguous range ({wraw}); not labeled exact_match")
        else:
            if pd.isna(wcnt):
                differences.append(None)
                prize_diffs.append(None)
                statuses.append("wikipedia_count_missing")
                notes.append("Wikipedia count could not be parsed as integer")
            else:
                diff = ours - int(wcnt)
                differences.append(diff)
                prize_diffs.append(prizes - int(wcnt))
                if diff == 0:
                    statuses.append("exact_match")
                    notes.append("Unique laureate count matches Wikipedia primary display count")
                else:
                    statuses.append("count_mismatch")
                    notes.append("Differs due to Wikipedia multi-country/residence attribution vs Nobel birth/founded countryNow")

    comp["difference"] = pd.Series(differences, dtype="Int64")
    comp["prize_vs_wiki_difference"] = pd.Series(prize_diffs, dtype="Int64")
    comp["match_status"] = statuses
    comp["notes"] = notes

    cols = [
        "country",
        "our_country_name",
        "wikipedia_country_name",
        "our_unique_laureates",
        "our_prize_rows",
        "wikipedia_count",
        "wikipedia_count_raw",
        "difference",
        "prize_vs_wiki_difference",
        "match_status",
        "notes",
    ]
    comp = comp[cols].sort_values(["our_unique_laureates", "country"], ascending=[False, True]).reset_index(drop=True)

    status_counts = comp["match_status"].value_counts().to_dict()
    wiki_stats = {
        "total_comparison_countries": len(comp),
        "countries_matched_both_sources": status_counts.get("exact_match", 0) + status_counts.get("count_mismatch", 0) + status_counts.get("wikipedia_count_missing", 0),
        "exact_matches": status_counts.get("exact_match", 0),
        "count_mismatches": status_counts.get("count_mismatch", 0),
        "only_in_our_data": status_counts.get("only_in_our_data", 0),
        "only_in_wikipedia": status_counts.get("only_in_wikipedia", 0),
        "multi_prize_extra_rows": int((nobel_with_country.shape[0]) - nobel_with_country["laureate_id"].nunique()),
    }
    return comp, wiki_stats


def validate_integration_result(result: IntegrationResult) -> dict[str, bool]:
    """Run Phase 9 integration validation checks."""
    stats = result.merge_stats
    issues = result.quality_issues
    df = result.integrated_df
    comp = result.country_comparison_df

    return {
        "nobel_row_count_preserved": stats.get("nobel_rows_before") == stats.get("nobel_rows_after") == len(df),
        "no_duplicate_population_keys": issues.get("duplicate_population_keys", 0) == 0,
        "unmatched_records_retained": (stats.get("matched_count", 0) + stats.get("unmatched_count", 0)) == len(df),
        "unmatched_file_matches_count": len(result.unmatched_df) == stats.get("unmatched_count", 0),
        "merge_uses_country_and_year": "standardized_country" in df.columns and "award_year" in df.columns,
        "matched_populations_positive": bool((df.loc[df["population_merge_status"] == "matched", "population"] > 0).all()),
        "wikipedia_comparison_non_empty": len(comp) > 0,
    }


def write_integration_report(result: IntegrationResult, report_path: Path) -> Path:
    """Write detailed Phase 7 integration_report.md."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    ms = result.merge_stats
    qi = result.quality_issues
    ws = ms.get("wikipedia_stats", {})

    lines = [
        "# Data Integration Report",
        "",
        f"Generated (UTC): `{result.generated_at_utc}`",
        "",
        "## 1. Source Summary",
        "",
        "| Source | Input File | Status / Owner | Rows | Columns | Key Fields |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for src in result.sources:
        lines.append(
            f"| {src.source_name} | `{src.input_file}` | {src.provenance_status} | {src.rows} | {src.columns} | `{', '.join(src.key_fields)}` |"
        )

    lines.extend([
        "",
        "## 2. Merge Statistics",
        "",
        f"- **Total Nobel records before merging:** {ms['nobel_rows_before']}",
        f"- **Total Nobel records after merging:** {ms['nobel_rows_after']}",
        f"- **Matched Nobel records (with non-null population):** {ms['matched_count']} ({ms['population_coverage_pct']:.2f}%)",
        f"- **Unmatched Nobel records retained:** {ms['unmatched_count']}",
        f"- **World Bank population rows (filtered to economies):** {ms['wb_rows_total']}",
        f"- **World Bank rows matched to a Nobel record:** {ms['wb_rows_matched']}",
        f"- **World Bank rows not matched to any Nobel record:** {ms['wb_rows_unmatched']}",
        f"- **Wikipedia comparison countries matched in both sources:** {ws.get('countries_matched_both_sources', 0)} (exact: {ws.get('exact_matches', 0)}, count mismatch: {ws.get('count_mismatches', 0)})",
        f"- **Countries found only in Nobel API data:** {ws.get('only_in_our_data', 0)}",
        f"- **Countries found only in Wikipedia summary:** {ws.get('only_in_wikipedia', 0)}",
        "",
        "### Population Merge Status Breakdown",
        "",
        "| Status | Nobel Rows |",
        "| --- | ---: |",
    ])
    for status, cnt in sorted(ms.get("status_breakdown", {}).items()):
        lines.append(f"| `{status}` | {cnt} |")

    lines.extend([
        "",
        "## 3. Data Quality Issues Identified",
        "",
        f"- **Missing `country_current` values:** {qi['missing_country_rows']} rows (including {qi['organization_missing_country_rows']} organization rows without a country).",
        f"- **Organization records:** {qi['organization_rows']} rows (kept distinct via `laureate_type == 'organization'`).",
        f"- **Historical vs current country differences (`country_historical != country_current`):** {qi['historical_differs_from_current_rows']} rows.",
        f"- **Invalid or missing Nobel award years:** {qi['invalid_nobel_years']} rows.",
        f"- **Invalid World Bank years:** {qi['invalid_population_years']} rows.",
        f"- **Duplicate population merge keys `(country, year)`:** {qi['duplicate_population_keys']} rows.",
        f"- **Missing population values in World Bank series:** {qi['missing_population_values_in_wb']} country-year cells.",
        f"- **Records flagged for manual review (`requires_manual_review`):** {qi['manual_review_rows']} rows.",
        f"- **World Bank coverage window:** {ms.get('wb_year_min')}–{ms.get('wb_year_max')} (Nobel prizes before {ms.get('wb_year_min')} or after {ms.get('wb_year_max')} cannot match a same-year population).",
        "",
        "### Unmatched Standardized Country Names vs World Bank",
        "",
    ])
    if qi["unmatched_country_names_in_wb"]:
        lines.append(
            "These `standardized_country` values did not match any World Bank `Country Name` directly "
            "(pending Person 4's reviewed `historical_country_mapping.csv` / canonical cross-source table):"
        )
        lines.append("")
        lines.append(", ".join(f"`{c}`" for c in qi["unmatched_country_names_in_wb"]))
    else:
        lines.append("- None.")

    lines.extend([
        "",
        "## 4. Merge Strategy & Counting Methodology",
        "",
        "- **Merge Keys:** `(standardized_country [normalized case/whitespace], award_year)` joined to World Bank `(country, year)`. Country alone is insufficient because population changes over time and must align with the prize award year.",
        "- **Country Standardization Logic:** Applies Person 4's `historical_country_mapping.csv` when present. While waiting for Person 4's reviewed mapping, uses Nobel API `countryNow.en` (`country_current`) without fabricating unreviewed historical or cross-source mappings.",
        "- **Join Type & Cardinality:** Left join (`how='left'`, `validate='many_to_one'`) from Nobel laureate-prize records to World Bank country-year rows so zero Nobel rows are ever dropped and no row multiplication can occur.",
        "- **Duplicate Handling:** Population keys are checked for duplicates prior to merging (`detect_duplicate_population_keys`). Strict mode raises immediately if duplicate `(country, year)` keys exist.",
        "- **Unmatched Preservation:** All unmatched Nobel records remain in `integrated_dataset.csv` with explicit `population_merge_status` and `unmatched_reason`, and are also exported to `merge_unmatched_records.csv`.",
        "- **Wikipedia Counting Method:** Our primary comparison count `our_unique_laureates` deduplicates by `(standardized_country, laureate_id)` so multi-prize laureates (e.g., Marie Curie, ICRC) are not double-counted as multiple people, while `our_prize_rows` preserves laureate-prize grain for transparency. Wikipedia is treated as a community-edited comparison source, not ground truth.",
        "",
        "## 5. Integration Validation Checks",
        "",
        "| Check | Passed |",
        "| --- | --- |",
    ])
    for name, passed in result.validation_checks.items():
        lines.append(f"| `{name}` | `{passed}` |")
    lines.append("")

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def run_integration(
    config_path: Path | None = None,
    nobel_input: Path | None = None,
    population_input: Path | None = None,
    wikipedia_input: Path | None = None,
    mapping_input: Path | None = None,
    output_dir: Path | None = None,
    report_output: Path | None = None,
    strict_duplicates: bool = True,
) -> IntegrationResult:
    """Execute the full Person 2 integration and comparison pipeline."""
    config = load_config(config_path)
    p2_out = config.get("person2_outputs", {})
    logger = configure_utc_logger(ROOT / config["paths"]["log"], name="person2.integration")

    nobel_df, nobel_meta = load_nobel_input(config, nobel_input=nobel_input)
    mapping_df, mapping_meta = load_country_mapping(config, mapping_input=mapping_input)
    pop_df, pop_meta = load_population_input(config, population_input=population_input)
    wiki_df, wiki_meta = load_wikipedia_input(config, wikipedia_input=wikipedia_input)

    integrated_df, unmatched_df, merge_stats, quality_issues = merge_nobel_with_population(
        nobel_df,
        pop_df,
        mapping_df=mapping_df,
        strict_duplicates=strict_duplicates,
    )
    comp_df, wiki_stats = compare_with_wikipedia(nobel_df, wiki_df, mapping_df=mapping_df)
    merge_stats["wikipedia_stats"] = wiki_stats

    result = IntegrationResult(
        integrated_df=integrated_df,
        unmatched_df=unmatched_df,
        country_comparison_df=comp_df,
        sources=[nobel_meta, pop_meta, wiki_meta, mapping_meta],
        merge_stats=merge_stats,
        quality_issues=quality_issues,
    )
    result.validation_checks = validate_integration_result(result)

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        integrated_path = output_dir / "integrated_dataset.csv"
        comp_path = output_dir / "country_comparison.csv"
        unmatched_path = output_dir / "merge_unmatched_records.csv"
    else:
        integrated_path = ROOT / p2_out.get("integrated_csv", "data/interim/integrated_dataset.csv")
        comp_path = ROOT / p2_out.get("country_comparison_csv", "data/interim/country_comparison.csv")
        unmatched_path = ROOT / p2_out.get("unmatched_csv", "data/interim/merge_unmatched_records.csv")

    report_path = report_output or (ROOT / p2_out.get("integration_report_md", "reports/integration_report.md"))

    integrated_path.parent.mkdir(parents=True, exist_ok=True)
    integrated_df.to_csv(integrated_path, index=False, encoding="utf-8")
    comp_df.to_csv(comp_path, index=False, encoding="utf-8")
    unmatched_df.to_csv(unmatched_path, index=False, encoding="utf-8")
    write_integration_report(result, report_path)

    logger.info(
        "Integration complete: nobel=%d matched=%d unmatched=%d wiki_countries=%d validation_passed=%s",
        merge_stats["nobel_rows_before"],
        merge_stats["matched_count"],
        merge_stats["unmatched_count"],
        wiki_stats["total_comparison_countries"],
        all(result.validation_checks.values()),
    )
    return result


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Integrate Nobel laureate-prize data with World Bank and Wikipedia.")
    parser.add_argument("--config", type=Path, default=None, help="Path to config.yaml.")
    parser.add_argument("--nobel-input", type=Path, default=None, help="Optional Nobel CSV input path.")
    parser.add_argument("--population-input", type=Path, default=None, help="Optional World Bank long CSV path.")
    parser.add_argument("--wikipedia-input", type=Path, default=None, help="Optional Wikipedia counts CSV path.")
    parser.add_argument("--mapping-input", type=Path, default=None, help="Optional country mapping CSV path.")
    parser.add_argument("--output-dir", type=Path, default=None, help="Optional directory for integrated CSV outputs.")
    parser.add_argument("--report-output", type=Path, default=None, help="Optional path for integration_report.md.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    result = run_integration(
        config_path=args.config,
        nobel_input=args.nobel_input,
        population_input=args.population_input,
        wikipedia_input=args.wikipedia_input,
        mapping_input=args.mapping_input,
        output_dir=args.output_dir,
        report_output=args.report_output,
    )
    ms = result.merge_stats
    print(
        f"Integration complete: rows={ms['nobel_rows_after']}, "
        f"matched={ms['matched_count']}, unmatched={ms['unmatched_count']}, "
        f"validation_passed={all(result.validation_checks.values())}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
