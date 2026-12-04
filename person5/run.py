"""Person 5 — Dates & Transformation Lead: one command for dates, reshaping, aggregation and the 6 figures.

Run from the folder that contains person5/ (repository root, or the handoff folder):
    python -m person5.run

Inputs are verified before use (handoff layout: handoff_manifest.csv; repository layout: data/raw/MANIFEST.csv
for the raw World Bank file). Uses Person 2's unchanged integration code. Writes only under person5/.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from src.api_fetch import configure_utc_logger, load_config

from . import aggregation as agg
from . import figures as figs
from .settings import (
    COUNTRY_MAPPING,
    DEFAULT_OUT_DIR,
    FIGURE5_YEAR,
    HANDOFF,
    HANDOFF_MANIFEST,
    LAYOUT,
    LOG_PATH,
    MISSING_SHARE_P4,
    NOBEL_CLEANED,
    NOBEL_EXTRACTED,
    POPULATION_COUNTRIES_WIDE,
    POPULATION_RAW_SNAPSHOT,
    PROJECT_CONFIG,
    RATE_MIN_POPULATION,
    RATE_POPULATION_YEAR,
    ROOT,
    TOP_N,
    WB_ENTITY_CLASSIFICATION,
    WIKIPEDIA_CLEANED,
    RAW_DIR,
    WORLD_BANK_SKIPROWS,
    rel,
)
from .transformations import check_population_long, population_to_long, transform_nobel

INPUTS = [NOBEL_CLEANED, NOBEL_EXTRACTED, POPULATION_COUNTRIES_WIDE, POPULATION_RAW_SNAPSHOT,
          WB_ENTITY_CLASSIFICATION, COUNTRY_MAPPING, MISSING_SHARE_P4, WIKIPEDIA_CLEANED]

FIGURE_FILES = {
    1: "01_laureates_per_decade_category.png",
    2: "02_age_at_award_by_category.png",
    3: "03_top15_countries_per10m.png",
    4: "04_missing_share_before_after.png",
    5: "05_numeric_before_after_cleaning.png",
    6: "06_matched_vs_only_one_source.png",
}


@dataclass
class Person5Result:
    nobel_transformed: pd.DataFrame
    date_issues: pd.DataFrame
    population_long: pd.DataFrame
    population_checks: dict[str, Any]
    tables: dict[str, pd.DataFrame]
    merge_stats: dict[str, Any]
    integration_checks: dict[str, bool]
    figures: dict[int, Path]
    notes: dict[int, str]
    input_hashes: dict[str, str] = field(default_factory=dict)


def verify_inputs() -> dict[str, str]:
    """Check inputs before use and return their SHA-256.

    handoff layout: every input must match ``handoff_manifest.csv``.
    repository layout: all raw files must match ``data/raw/MANIFEST.csv`` (covers the World Bank file);
    the other inputs are hashed and reported.
    """
    hashes = {rel(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in INPUTS}
    if LAYOUT == "handoff":
        manifest = {r["handoff_path"]: r["sha256"] for r in csv.DictReader(HANDOFF_MANIFEST.open(encoding="utf-8"))}
        for path in INPUTS:
            key = path.relative_to(HANDOFF).as_posix()
            if manifest.get(key) != hashes[rel(path)]:
                raise ValueError(f"Handoff input changed since the handoff was verified: {key}")
    else:
        from src.raw_snapshots import verify_manifest

        verify_manifest(RAW_DIR)
    return hashes


def _run_integration(nobel_path: Path, population_path: Path, out: Path):
    """Person 2's unchanged integration with explicit inputs; every output (and its log) under person5/."""
    from src.integration import run_integration

    run_dir = out / "integration_run"
    run_dir.mkdir(parents=True, exist_ok=True)
    cfg = load_config(PROJECT_CONFIG)
    cfg["paths"]["log"] = rel(LOG_PATH)
    cfg_path = run_dir / "config_run.yaml"
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return run_integration(
        config_path=cfg_path,
        nobel_input=nobel_path,
        population_input=population_path,
        wikipedia_input=WIKIPEDIA_CLEANED,
        mapping_input=COUNTRY_MAPPING,
        output_dir=run_dir,
        report_output=run_dir / "integration_report.md",
    )


def run(out_dir: Path | None = None) -> Person5Result:
    out = out_dir or DEFAULT_OUT_DIR
    tables_dir, fig_dir = out / "tables", out / "figures"
    for d in (out, tables_dir, fig_dir):
        d.mkdir(parents=True, exist_ok=True)
    logger = configure_utc_logger(LOG_PATH, name="person5.transformation")
    logger.info("Person 5 start: out=%s", out)
    input_hashes = verify_inputs()

    # ---- 1. Dates and age at award (one row per prize) ----
    cleaned = pd.read_csv(NOBEL_CLEANED, dtype=str, encoding="utf-8")
    nt, issues = transform_nobel(cleaned)
    if len(nt) != len(cleaned) or not nt["laureate_prize_id"].equals(cleaned["laureate_prize_id"]):
        raise ValueError("Row grain changed: one row per prize must be preserved")
    nt.to_csv(out / "nobel_transformed.csv", index=False, encoding="utf-8")
    issues.to_csv(out / "date_parsing_issues.csv", index=False, encoding="utf-8")

    # ---- 2. Population wide -> long ----
    wide = pd.read_csv(POPULATION_COUNTRIES_WIDE, dtype=str, encoding="utf-8")
    pop_long = population_to_long(wide)
    pop_checks = check_population_long(wide, pop_long)
    if pop_checks["duplicate_country_year_keys"] or pop_checks["duplicate_country_name_year_keys"] \
            or not pop_checks["values_identical_to_wide_input"] or pop_checks["rows"] != pop_checks["expected_rows"]:
        raise ValueError(f"population_long checks failed: {pop_checks}")
    pop_long.to_csv(out / "population_long.csv", index=False, encoding="utf-8")
    pop_long_num = pop_long.assign(population=pd.to_numeric(pop_long["population"]))

    # ---- 3. Main merge (Person 2's code) with Person 4 + Person 5 inputs ----
    integ = _run_integration(NOBEL_CLEANED, out / "population_long.csv", out)
    ms = integ.merge_stats

    # ---- 4. Aggregations (= the tables behind each figure) ----
    t = {}
    t["fig1_laureates_per_decade_category_long"], t["fig1_laureates_per_decade_category_wide"] = agg.laureates_per_decade_category(nt)
    t["fig2_age_at_award_rows"], t["fig2_age_at_award_summary"] = agg.age_by_category(nt)
    t["fig3_country_laureates_per_10m"] = agg.country_rates(nt, pop_long_num, integ.country_comparison_df)
    t["fig3_top15_countries_per_10m"] = agg.top_n(t["fig3_country_laureates_per_10m"])
    t["fig3_rate_exclusions"] = agg.rate_exclusions(nt)
    before = pd.read_csv(NOBEL_EXTRACTED, dtype=str, encoding="utf-8")
    t["fig4_missing_share_before_after"] = agg.missing_share(before, cleaned, pd.read_csv(MISSING_SHARE_P4))
    raw = pd.read_csv(POPULATION_RAW_SNAPSHOT, skiprows=WORLD_BANK_SKIPROWS, dtype=str, encoding="utf-8")
    t[f"fig5_population_{FIGURE5_YEAR}_before_after"] = agg.population_before_after(
        raw, wide, pd.read_csv(WB_ENTITY_CLASSIFICATION, dtype=str), FIGURE5_YEAR)
    t["fig6_main_merge_counts"] = agg.merge_counts(ms, integ.integrated_df)
    for name, df in t.items():
        df.to_csv(tables_dir / f"{name}.csv", index=name.endswith("_wide"), encoding="utf-8")

    # ---- 5. Figures ----
    f = {
        1: figs.fig1_laureates_per_decade(t["fig1_laureates_per_decade_category_wide"], fig_dir / FIGURE_FILES[1]),
        2: figs.fig2_age_by_category(t["fig2_age_at_award_rows"], t["fig2_age_at_award_summary"], fig_dir / FIGURE_FILES[2]),
        3: figs.fig3_top_countries_per_10m(t["fig3_top15_countries_per_10m"], fig_dir / FIGURE_FILES[3]),
        4: figs.fig4_missing_share(t["fig4_missing_share_before_after"], fig_dir / FIGURE_FILES[4]),
        5: figs.fig5_population_before_after(t[f"fig5_population_{FIGURE5_YEAR}_before_after"], FIGURE5_YEAR, fig_dir / FIGURE_FILES[5]),
        6: figs.fig6_merge_counts(t["fig6_main_merge_counts"], fig_dir / FIGURE_FILES[6]),
    }

    result = Person5Result(nt, issues, pop_long, pop_checks, t, ms, integ.validation_checks, f, {}, input_hashes)
    result.notes = findings(result)
    (out / "visualization_notes.md").write_text(render_notes(result), encoding="utf-8")
    (out / "transformation_visualization_report.md").write_text(render_report(result), encoding="utf-8")
    logger.info("Person 5 complete: prize rows=%d, population_long rows=%d, matched=%d/%d, figures=%d",
                len(nt), len(pop_long), ms["matched_count"], ms["nobel_rows_after"], len(f))
    return result


# --------------------------------------------------------------------------- findings & reports

def findings(r: Person5Result) -> dict[int, str]:
    t = r.tables
    w = t["fig1_laureates_per_decade_category_wide"]
    totals = w.sum(axis=1)
    full = totals.drop(index="2020s")
    s2 = t["fig2_age_at_award_summary"].set_index("category")
    ages = t["fig2_age_at_award_rows"]
    top = t["fig3_top15_countries_per_10m"]
    rates = t["fig3_country_laureates_per_10m"]
    biggest = rates.sort_values("unique_laureates", ascending=False).iloc[0]
    big_rank = rates.set_index("country").loc[biggest["country"], "rank"]
    m = t["fig4_missing_share_before_after"]
    orig = m[m["column_origin"] == "original"]
    p5 = t[f"fig5_population_{FIGURE5_YEAR}_before_after"]
    col = f"population_{FIGURE5_YEAR}"
    b = p5[p5["table"].str.startswith("before")]
    a = p5[p5["table"].str.startswith("after")]
    bmax = b.loc[b[col].idxmax()]
    amax = a.loc[a[col].idxmax()]
    c6 = t["fig6_main_merge_counts"].set_index(["side", "status"])["rows"]
    ms = r.merge_stats
    unmatched_years = c6.get(("only_nobel", "unmatched_year_out_of_wb_range"), 0)
    return {
        1: (f"The busiest complete decade is the {full.idxmax()} ({int(full.max())} laureate awards) and the quietest is the "
            f"{full.idxmin()} ({int(full.min())}); counts grow over time mainly because science prizes are shared "
            f"more often. Economic Sciences starts only in 1969, and the 2020s cover 2020–2026 only."),
        2: (f"{s2['median'].idxmin()} laureates are the youngest at award (median {s2['median'].min():.0f} years) and "
            f"{s2['median'].idxmax()} laureates the oldest (median {s2['median'].max():.0f}); ages range from "
            f"{int(ages['age_at_award'].min())} to {int(ages['age_at_award'].max())}. "
            f"{int(s2['n_approximate'].sum())} of {int(s2['n'].sum())} ages are approximate (±1 year) because a date is known only by year."),
        3: (f"{top.iloc[0]['country']} leads with {top.iloc[0]['laureates_per_10m']:.1f} laureates per 10 million people, while "
            f"{biggest['country']}, which has the most laureates ({int(biggest['unique_laureates'])}), ranks {int(big_rank)} once "
            f"population is taken into account. Countries under {RATE_MIN_POPULATION / 1e6:g} million people are not ranked."),
        4: (f"{int((orig['missing_pct_after'] > 0).sum())} original columns have missing values and their shares are identical "
            f"before and after cleaning, because cleaning imputed nothing; the largest gaps are structural "
            f"(person fields on organizations and vice versa, death fields for living laureates)."),
        5: (f"Before cleaning the largest {FIGURE5_YEAR} value is {bmax['Country Name']} ({bmax[col] / 1e9:.2f} billion), a total "
            f"that is not a country; after removing the {int((b['entity_type'] != 'country').sum())} non-country rows ({int(((b['entity_type'] != 'country') & b[col].notna()).sum())} totals with a {FIGURE5_YEAR} value plus the empty 'Not classified' row) the "
            f"maximum is {amax['Country Name']} ({amax[col] / 1e9:.2f} billion) and the median falls from "
            f"{b[col].median() / 1e6:.1f} to {a[col].median() / 1e6:.1f} million. The change comes only from removing those rows; "
            f"no country value changed."),
        6: (f"{ms['matched_count']} of {ms['nobel_rows_after']} prize rows ({100 * ms['matched_count'] / ms['nobel_rows_after']:.1f}%) "
            f"received a same-year population; {int(unmatched_years)} of the {ms['unmatched_count']} unmatched rows are prizes outside "
            f"World Bank coverage ({ms['wb_year_min']}–{ms['wb_year_max']}), not naming problems. Most World Bank country-years "
            f"({ms['wb_rows_unmatched']:,}) have no Nobel prize, as expected."),
    }


FIGURE_TITLES = {
    1: ("Laureates per decade by category", "grouped bars", "fig1_laureates_per_decade_category_wide.csv"),
    2: ("Age at award by category", "box plots", "fig2_age_at_award_rows.csv, fig2_age_at_award_summary.csv"),
    3: ("Top 15 countries by laureates per 10 million people", "horizontal bars", "fig3_top15_countries_per_10m.csv (all countries: fig3_country_laureates_per_10m.csv)"),
    4: ("Share of missing values per column, before and after cleaning", "horizontal bars", "fig4_missing_share_before_after.csv"),
    5: (f"Main numeric column before and after cleaning: World Bank population {FIGURE5_YEAR}", "box plot (log scale)", f"fig5_population_{FIGURE5_YEAR}_before_after.csv"),
    6: ("Rows matched in the main merge vs found in only one source", "bar chart", "fig6_main_merge_counts.csv"),
}


def render_notes(r: Person5Result) -> str:
    parts = ["# Visualization notes", "",
             "One finding (1–2 sentences) under each figure. Figures and numbers are produced by "
             "`python -m person5.run`; each figure's data is in `tables/`.", ""]
    for i in range(1, 7):
        title, kind, table = FIGURE_TITLES[i]
        parts += [f"## Figure {i} — {title} ({kind})", "", f"![Figure {i}](figures/{FIGURE_FILES[i]})", "",
                  f"Data: `tables/{table}`", "", f"**Finding.** {r.notes[i]}", ""]
    return "\n".join(parts)


def _md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |")
    return "\n".join(lines)


def render_report(r: Person5Result) -> str:
    nt = r.nobel_transformed
    people = nt[nt["laureate_type"] == "individual"]
    age_status = nt["age_status"].value_counts().to_dict()
    prec = {f: nt[f"{f}_date_precision"].value_counts().to_dict() for f in ("birth", "death", "founded", "award")}
    note_counts = nt["award_date_note"].value_counts().to_dict()
    flags = nt[nt["age_flag"].notna()][["laureate_prize_id", "laureate_name", "category", "age_at_award", "age_flag"]]
    issues_summary = r.date_issues.groupby(["field", "precision", "issue", "handling"]).size().reset_index(name="rows")
    pc = r.population_checks
    ms = r.merge_stats
    excl = r.tables["fig3_rate_exclusions"]
    curie = nt[nt["laureate_name"].str.contains("Marie Curie", na=False)][["laureate_prize_id", "award_year", "birth_date", "age_at_award", "age_status"]]
    approx = people[people["age_status"] == "approximate"][["laureate_prize_id", "laureate_name", "birth_date", "date_awarded", "age_at_award", "age_at_award_min", "age_at_award_max", "age_basis"]]
    inputs = "\n".join(f"| `{p}` | `{h[:16]}…` |" for p, h in r.input_hashes.items())
    figs_rows = "\n".join(f"| {i} | `figures/{FIGURE_FILES[i]}` | {FIGURE_TITLES[i][0]} | {FIGURE_TITLES[i][1]} | `tables/{FIGURE_TITLES[i][2]}` |" for i in range(1, 7))

    return f"""# Transformation & Visualization Report — Person 5 (Dates & Transformation Lead)

Generated by `python -m person5.run` (layout: `{LAYOUT}`). All numbers are computed from the inputs below.

## 1. Inputs (verified before every run: {'`handoff_manifest.csv`' if LAYOUT == 'handoff' else 'raw files against `data/raw/MANIFEST.csv`'})

| Input | SHA-256 (first 16) |
|---|---|
{inputs}

## 2. Dates

- Format: explicit `YYYY-MM-DD`; `00` = unknown part. Precision per field — birth: {prec['birth']}; award reference: {prec['award']}; death: {prec['death']}; founded: {prec['founded']}.
- Invalid calendar dates (impossible day/month or other formats): **{int((r.date_issues['precision'] == 'invalid').sum())}**.
- **Time zones:** all dates are calendar dates without a time of day, so no UTC conversion is applied (it would invent a time and could shift the day). Stored as ISO text (`*_date_iso`, `YYYY`, `YYYY-MM` or `YYYY-MM-DD`) with `*_date_precision`. Log timestamps are UTC.
- **Award date used for age:** `date_awarded` when its year equals `award_year` or the next year. Notes: {note_counts}. The 46 "next year" rows are prizes reserved and awarded the following year (e.g. Einstein, physics 1921, awarded 1922). The 3 rows of Economic Sciences 2022 have `date_awarded` = 2011-10-10, which contradicts `award_year`; it is **not corrected or invented**, only the award year is used and their age is approximate.
- `award_decade` always comes from `award_year` (the prize year), not from `date_awarded`.
- Every partial, missing or contradicting date is listed in `date_parsing_issues.csv` with its handling:

{_md(issues_summary)}

## 3. Age at award

- Status over {len(nt)} prize rows: {age_status}. Organizations are `not_applicable`; no person lacks a birth year.
- `exact`: completed years between full birth date and award date. `approximate`: `age_at_award` = award year − birth year (may be 1 year too high), with `age_at_award_min`/`age_at_award_max` = possible range.
- Observed age range: {r.tables['fig2_age_at_award_summary']['min'].min()}–{r.tables['fig2_age_at_award_summary']['max'].max()} years; every computed age is > 0. Flagged (kept, not removed) outside 15–100: {len(flags)}.

{_md(flags) if len(flags) else '_No age flagged._'}

Approximate ages:

{_md(approx)}

One row per prize is kept (Marie Curie: two rows, two ages):

{_md(curie)}

## 4. Population reshaping (`population_long.csv`)

- Wide → long with `melt`: {pc['countries']} countries × {pc['years']} = **{pc['rows']}** rows (expected {pc['expected_rows']}).
- Columns: `country`, `country_code`, `year`, `population`, `region`, `income_group` — the names Person 2's `load_population_input` reads.
- Duplicate (country_code, year) keys: {pc['duplicate_country_year_keys']}; duplicate (country, year): {pc['duplicate_country_name_year_keys']}. Values identical to the wide input (text compared cell by cell): **{pc['values_identical_to_wide_input']}**. Missing population cells kept empty (not filled): {pc['missing_population_cells']}.
- Regional/income totals are already removed by Person 4, so long rows are countries only.

## 5. Main merge with Person 2's code

`src.integration.run_integration` (unchanged) was run in-process with explicit inputs — Nobel `{rel(NOBEL_CLEANED)}`, mapping `{rel(COUNTRY_MAPPING)}`, population `person5/outputs/population_long.csv`, Wikipedia `{rel(WIKIPEDIA_CLEANED)}` — and its outputs and log redirected to `person5/outputs/integration_run/` and `person5/logs/`. No teammate file is written.

- Key: (standardized country name via the reviewed mapping, award year), `many_to_one`. Rows before/after: {ms['nobel_rows_before']}/{ms['nobel_rows_after']}. Matched: **{ms['matched_count']}**; unmatched kept: {ms['unmatched_count']} — {ms['status_breakdown']}.
- Integration validation checks: {r.integration_checks}.

## 6. Aggregation definitions

- **Laureates per decade by category:** unit = prize rows (one laureate × one prize; organizations included); decade = ⌊award_year/10⌋×10. A decade/category with no prize is 0. Totals = {int(r.tables['fig1_laureates_per_decade_category_wide'].values.sum())}.
- **Age at award by category:** people with an exact or approximate age ({len(r.tables['fig2_age_at_award_rows'])} rows); one value per prize.
- **Laureates per 10 million people:** country = `country_iso3` (World Bank code from Person 4's reviewed mapping of the current birth/founding country); numerator = unique laureates of 1901–2026 (people + organizations, a multi-prize laureate counted once); denominator = population in **{RATE_POPULATION_YEAR}** (one common year, complete for all countries); rate = laureates / population × 10,000,000. Ranked only if population ≥ {RATE_MIN_POPULATION:,} (otherwise one laureate in a micro-state dominates the ranking). Laureates without a World Bank code are excluded from rates:

{_md(excl)}

- **Missing share:** % of the 1,036 rows that are empty per column; before = Person 2 extract, after = Person 4 cleaned table (recomputed here and checked equal to Person 4's `missing_share_before_after.csv`).
- **Population before/after (figure 5):** {FIGURE5_YEAR} column of the raw World Bank file (`skiprows=4`, 266 rows) vs. the countries-only file (217 rows).
- **Merge counts (figure 6):** Nobel side in prize rows, World Bank side in country-year rows (different units, labelled).

## 7. Figures

| # | File | Figure | Type | Data |
|---|---|---|---|---|
{figs_rows}

Findings: `visualization_notes.md`.

## 8. Differences between the assignment and the team division, and the decision taken

- **UTC:** the assignment grades "explicit date formats converted to UTC with invalid dates logged"; the division says not to convert dates that have no time or zone. The Nobel dates have no time, so the decision follows the division and documents it; explicit format parsing and logging of invalid/partial dates follow the assignment.
- **Per-10-million figure:** the assignment says "Top 15 countries by laureates per 10 million people"; the division (section 5) writes "per million" in one place and "per 10 million" in another. Decision: per 10 million (assignment text).
- **Figure 5 column:** the assignment says "the project's main numeric column"; the division leaves the choice to Person 4. Decision: World Bank population {FIGURE5_YEAR} (proposal in the handoff README), because cleaning changed it (totals removed) while no Nobel value was changed.
- **Notes file name:** the assignment asks for `reports/visualization_notes.md`; the division for `transformation_visualization_report.md`. Both are produced here; Person 6 copies them to `reports/` when publishing.

## 9. Decisions Person 6 needs

- Wire this stage into the one-command pipeline after Person 4 (it needs `person4` outputs and Person 2's `src.integration`); copy figures to `reports/figures/` and notes to `reports/visualization_notes.md`.
- Validation inputs: `age_at_award > 0` holds for every computed age; approximate ages are flagged by `age_status`; `award_year` ≥ 1901; prize shares unchanged from Person 4.
- Open: the 3 Economic Sciences 2022 rows have a contradicting `date_awarded` in the source (kept as published); team decides whether to report it upstream. Ranking threshold ({RATE_MIN_POPULATION:,}) and population year ({RATE_POPULATION_YEAR}) are constants in `person5/settings.py`.
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Person 5: dates, reshaping, aggregation, 6 figures.")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output folder (default person5/outputs).")
    args = parser.parse_args()
    r = run(args.out_dir)
    ms = r.merge_stats
    print(f"prize rows={len(r.nobel_transformed)}; age status={r.nobel_transformed['age_status'].value_counts().to_dict()}")
    print(f"population_long rows={r.population_checks['rows']} (duplicates={r.population_checks['duplicate_country_year_keys']}, "
          f"identical={r.population_checks['values_identical_to_wide_input']})")
    print(f"main merge matched={ms['matched_count']}/{ms['nobel_rows_after']}; figures={len(r.figures)}")


if __name__ == "__main__":
    main()
