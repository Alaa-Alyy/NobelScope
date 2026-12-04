"""Tests for Person 5 (Dates & Transformation). Run from the project root:
python -m pytest person5/tests   (from the folder that contains person5/)
"""
from __future__ import annotations

import pandas as pd
import pytest

from person5.dates import age_at_award, award_reference, parse_partial_date
from person5.settings import (
    NOBEL_CLEANED,
    POPULATION_COUNTRIES_WIDE,
    PROJECT_CONFIG,
    RATE_MIN_POPULATION,
    RATE_POPULATION_YEAR,
)
from person5.transformations import population_to_long

FIGURES = ["01_laureates_per_decade_category.png", "02_age_at_award_by_category.png", "03_top15_countries_per10m.png",
           "04_missing_share_before_after.png", "05_numeric_before_after_cleaning.png", "06_matched_vs_only_one_source.png"]


# ------------------------------------------------------------------ isolation

def test_stage_changes_nothing_outside_person5(p5):
    changed = sorted(k for k in set(p5["before"]) | set(p5["after"]) if p5["before"].get(k) != p5["after"].get(k))
    assert changed == []


# ------------------------------------------------------------------ date parsing

@pytest.mark.parametrize("raw, precision, iso", [
    ("1867-11-07", "day", "1867-11-07"),
    ("1948-00-00", "year", "1948"),
    ("1948-05-00", "month", "1948-05"),
    ("1900-02-30", "invalid", None),   # impossible date
    ("1900-13-01", "invalid", None),   # month out of range
    ("1900-00-05", "invalid", None),   # day without month
    ("07/11/1867", "invalid", None),   # other format: never guessed
    ("", "missing", None),
    (None, "missing", None),
    (float("nan"), "missing", None),
])
def test_parse_partial_date(raw, precision, iso):
    p = parse_partial_date(raw)
    assert p.precision == precision and p.iso == iso


def test_exact_age_counts_birthday_after_award_date():
    birth = parse_partial_date("1953-12-13")
    assert age_at_award(birth, parse_partial_date("2022-10-10"), "individual")["age_at_award"] == 68
    assert age_at_award(birth, parse_partial_date("2022-12-13"), "individual")["age_at_award"] == 69


def test_year_only_birth_gives_approximate_age_with_range():
    a = age_at_award(parse_partial_date("1948-00-00"), parse_partial_date("2021-10-07"), "individual")
    assert (a["age_status"], a["age_at_award"], a["age_at_award_min"], a["age_at_award_max"]) == ("approximate", 73, 72, 73)


def test_month_only_birth_range():
    a = age_at_award(parse_partial_date("1950-10-00"), parse_partial_date("2000-10-15"), "individual")
    assert a["age_status"] == "approximate" and (a["age_at_award_min"], a["age_at_award_max"]) == (49, 50)


def test_organizations_and_missing_birth():
    assert age_at_award(parse_partial_date(None), parse_partial_date("1917-12-10"), "organization")["age_status"] == "not_applicable"
    assert age_at_award(parse_partial_date(None), parse_partial_date("1917-12-10"), "individual")["age_status"] == "not_computable"


def test_award_reference_accepts_next_year_but_rejects_contradiction():
    ref, note = award_reference("1922-11-09", "1921")
    assert ref.precision == "day" and "reserved" in note
    ref, note = award_reference("2011-10-10", "2022")
    assert ref.precision == "year" and ref.year == 2022 and "contradicts" in note


# ------------------------------------------------------------------ real data: dates & ages

def test_one_row_per_prize_and_original_columns_unchanged(p5):
    nt = pd.read_csv(p5["out"] / "nobel_transformed.csv", dtype=str)
    cleaned = pd.read_csv(NOBEL_CLEANED, dtype=str)
    assert len(nt) == 1036 and nt["laureate_prize_id"].is_unique
    pd.testing.assert_frame_equal(nt[cleaned.columns], cleaned)


def test_age_statuses_and_values(p5):
    nt = p5["result"].nobel_transformed
    assert nt["age_status"].value_counts().to_dict() == {"exact": 979, "approximate": 26, "not_applicable": 31}
    assert (nt.loc[nt["laureate_type"] == "organization", "age_status"] == "not_applicable").all()
    ages = nt["age_at_award"].dropna()
    assert (ages > 0).all()
    curie = nt[nt["laureate_name"].str.contains("Marie Curie", na=False)].set_index("prize_id")["age_at_award"]
    assert curie.to_dict() == {"phy_1903": 36, "che_1911": 44}
    approx = nt[nt["age_status"] == "approximate"]
    assert ((approx["age_at_award_max"] - approx["age_at_award_min"]) == 1).all()


def test_every_partial_or_contradicting_date_is_documented(p5):
    issues = p5["result"].date_issues
    nt = p5["result"].nobel_transformed
    year_only = set(nt.loc[nt["birth_date_precision"] == "year", "laureate_prize_id"])
    assert year_only == set(issues.loc[(issues["field"] == "birth_date") & (issues["precision"] == "year"), "laureate_prize_id"])
    contradicting = issues[issues["issue"].str.contains("contradicts", na=False)]
    assert sorted(contradicting["laureate_prize_id"]) == ["1021_eco_2022", "1022_eco_2022", "1023_eco_2022"]
    assert issues["handling"].notna().all()


def test_decade_from_award_year(p5):
    nt = p5["result"].nobel_transformed
    assert (nt["award_decade"] == nt["award_year"].astype(int) // 10 * 10).all()
    einstein = nt[nt["laureate_prize_id"] == "26_phy_1921"].iloc[0]
    assert einstein["award_decade"] == 1920 and einstein["award_date_iso"] == "1922-11-09"


# ------------------------------------------------------------------ population_long

def test_population_long_unique_keys_and_identical_values(p5):
    checks = p5["result"].population_checks
    assert checks["rows"] == checks["expected_rows"] == 217 * 66
    assert checks["duplicate_country_year_keys"] == 0 and checks["duplicate_country_name_year_keys"] == 0
    assert checks["values_identical_to_wide_input"] is True


def test_population_long_spot_values():
    wide = pd.read_csv(POPULATION_COUNTRIES_WIDE, dtype=str)
    long = population_to_long(wide).set_index(["country_code", "year"])
    assert long.loc[("SWE", 2025), "population"] == wide.set_index("Country Code").loc["SWE", "2025"]
    assert long.loc[("USA", 1960), "population"] == wide.set_index("Country Code").loc["USA", "1960"]


def test_population_long_works_with_person2_integration(p5):
    from pathlib import Path

    from src.api_fetch import load_config
    from src.integration import load_population_input

    pop, meta = load_population_input(load_config(PROJECT_CONFIG), population_input=Path(p5["out"] / "population_long.csv"))
    assert meta.provenance_status == "explicit_input"
    assert {"country", "year", "population", "country_code"} <= set(pop.columns)
    ms = p5["result"].merge_stats
    assert ms["nobel_rows_before"] == ms["nobel_rows_after"] == 1036
    assert ms["matched_count"] == 697
    assert all(p5["result"].integration_checks.values())


# ------------------------------------------------------------------ aggregations & figures

def test_decade_category_totals(p5):
    wide = p5["result"].tables["fig1_laureates_per_decade_category_wide"]
    assert int(wide.values.sum()) == 1036
    assert list(wide.columns) == sorted(wide.columns)
    assert wide.loc["1960s", "Economic Sciences"] == 2  # first awarded 1969


def test_rates_definition(p5):
    rates = p5["result"].tables["fig3_country_laureates_per_10m"]
    nt = p5["result"].nobel_transformed
    sweden = rates.set_index("country_code").loc["SWE"]
    assert sweden["unique_laureates"] == nt.loc[nt["country_iso3"] == "SWE", "laureate_id"].nunique()
    expected = round(sweden["unique_laureates"] / sweden[f"population_{RATE_POPULATION_YEAR}"] * 1e7, 3)
    assert sweden["laureates_per_10m"] == expected
    top = p5["result"].tables["fig3_top15_countries_per_10m"]
    assert len(top) == 15 and top["laureates_per_10m"].is_monotonic_decreasing
    assert (top[f"population_{RATE_POPULATION_YEAR}"] >= RATE_MIN_POPULATION).all()
    assert int(rates["unique_laureates"].sum()) + 7 == nt["laureate_id"].nunique()  # 7 laureates without a code


def test_missing_share_matches_person4(p5):
    t = p5["result"].tables["fig4_missing_share_before_after"]
    original = t[t["column_origin"] == "original"]
    assert (original["missing_pct_before"] == original["missing_pct_after"]).all()


def test_figure5_difference_is_only_the_removed_totals(p5):
    t = p5["result"].tables["fig5_population_2025_before_after"]
    before = t[t["table"].str.startswith("before")].set_index("Country Code")
    after = t[t["table"].str.startswith("after")].set_index("Country Code")
    removed = set(before.index) - set(after.index)
    assert len(removed) == 49 and set(before.loc[list(removed), "entity_type"]) == {"aggregate", "unclassified"}
    assert set(after.index) <= set(before.index)
    assert before.loc[after.index, "population_2025"].equals(after["population_2025"])  # no country value changed


def test_merge_counts_add_up(p5):
    c = p5["result"].tables["fig6_main_merge_counts"]
    total = c[(c["side"] == "only_nobel") & (c["status"] == "all reasons")]["rows"].iloc[0]
    parts = c[(c["side"] == "only_nobel") & (c["status"] != "all reasons")]["rows"].sum()
    matched = c[c["side"] == "matched"]["rows"].iloc[0]
    assert total == parts and matched + total == 1036


def test_six_figures_tables_and_notes_written(p5):
    out = p5["out"]
    for name in FIGURES:
        path = out / "figures" / name
        assert path.exists() and path.stat().st_size > 10_000, name
    assert len(list((out / "tables").glob("*.csv"))) >= 9
    notes = (out / "visualization_notes.md").read_text(encoding="utf-8")
    assert notes.count("**Finding.**") == 6
    for name in FIGURES:
        assert name in notes


def test_outputs_reproducible(p5, tmp_path):
    from person5.run import run

    run(tmp_path)
    for name in ("nobel_transformed.csv", "population_long.csv", "date_parsing_issues.csv", "visualization_notes.md",
                 "transformation_visualization_report.md"):
        assert (tmp_path / name).read_bytes() == (p5["out"] / name).read_bytes(), name
    for csv_path in (p5["out"] / "tables").glob("*.csv"):
        assert (tmp_path / "tables" / csv_path.name).read_bytes() == csv_path.read_bytes(), csv_path.name
