"""Aggregations behind the six figures (Person 5). Every figure is drawn only from these tables."""
from __future__ import annotations

import pandas as pd

from .settings import RATE_MIN_POPULATION, RATE_POPULATION_YEAR, TOP_N


def laureates_per_decade_category(nt: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Unit = prize rows (one laureate winning one prize). A laureate with prizes in two decades counts
    once in each; organizations are included. Returns (long table, decade x category wide table)."""
    long = (nt.groupby(["award_decade", "award_decade_label", "category"])
            .agg(prize_rows=("laureate_prize_id", "count"), unique_laureates=("laureate_id", "nunique"),
                 first_year=("award_year", "min"), last_year=("award_year", "max"))
            .reset_index())
    wide = (long.pivot(index="award_decade_label", columns="category", values="prize_rows")
            .fillna(0).astype(int).sort_index(axis=0).sort_index(axis=1))
    wide.index.name = "decade"
    return long, wide


def age_by_category(nt: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """People only, with a computable age (exact or approximate). Returns (plot rows, summary)."""
    rows = nt[nt["age_status"].isin(["exact", "approximate"])][
        ["laureate_prize_id", "laureate_name", "category", "award_year", "age_at_award", "age_status"]].copy()
    rows["age_at_award"] = rows["age_at_award"].astype(int)
    g = rows.groupby("category")["age_at_award"]
    summary = pd.DataFrame({
        "n": g.size(),
        "n_exact": rows[rows["age_status"] == "exact"].groupby("category").size(),
        "n_approximate": rows[rows["age_status"] == "approximate"].groupby("category").size(),
        "min": g.min(), "q1": g.quantile(0.25), "median": g.median(), "mean": g.mean().round(1),
        "q3": g.quantile(0.75), "max": g.max(),
    }).fillna({"n_approximate": 0}).astype({"n_approximate": int}).sort_values("median")
    summary.index.name = "category"
    return rows, summary.reset_index()


def country_rates(nt: pd.DataFrame, pop_long: pd.DataFrame, comparison: pd.DataFrame | None = None) -> pd.DataFrame:
    """Laureates per 10 million people by current (birth/founding) country.

    * Country = Person 4's ``country_iso3`` (World Bank code of ``country_current_standardized``).
    * Numerator = unique laureates (people + organizations) of all years 1901-2026; a laureate with two
      prizes counts once.
    * Denominator = population in ``RATE_POPULATION_YEAR`` (same year for every country, so rates are comparable).
    * Ranked only when that population >= ``RATE_MIN_POPULATION``.
    * Laureates without a World Bank code (Taiwan, 6 rows without country) cannot get a rate; listed separately.
    """
    with_code = nt[nt["country_iso3"].notna()]
    counts = (with_code.groupby(["country_iso3", "country_current_standardized"])
              .agg(unique_laureates=("laureate_id", "nunique"), prize_rows=("laureate_prize_id", "count"))
              .reset_index().rename(columns={"country_iso3": "country_code", "country_current_standardized": "country"}))
    pop = pop_long[pop_long["year"] == RATE_POPULATION_YEAR][["country_code", "population"]].copy()
    pop["population"] = pd.to_numeric(pop["population"])
    out = counts.merge(pop, on="country_code", how="left", validate="one_to_one")
    out = out.rename(columns={"population": f"population_{RATE_POPULATION_YEAR}"})
    popcol = f"population_{RATE_POPULATION_YEAR}"
    out["laureates_per_10m"] = (out["unique_laureates"] / out[popcol] * 10_000_000).round(3)
    out["eligible_for_ranking"] = out[popcol] >= RATE_MIN_POPULATION
    if comparison is not None:
        wiki = comparison[["country", "wikipedia_count", "match_status"]].rename(
            columns={"wikipedia_count": "wikipedia_laureate_count", "match_status": "wikipedia_comparison_status"})
        out = out.merge(wiki, on="country", how="left", validate="one_to_one")
    out = out.sort_values(["eligible_for_ranking", "laureates_per_10m", "country"], ascending=[False, False, True])
    out["rank"] = None
    eligible = out["eligible_for_ranking"]
    out.loc[eligible, "rank"] = range(1, int(eligible.sum()) + 1)
    return out.reset_index(drop=True)


def rate_exclusions(nt: pd.DataFrame) -> pd.DataFrame:
    no_code = nt[nt["country_iso3"].isna()]
    return (no_code.assign(reason=no_code["country_mapping_status"].map({
        "missing_country": "no country in the Nobel API", "approved_no_world_bank_equivalent": "no World Bank population (Taiwan)",
    }).fillna(no_code["country_mapping_status"]))
        .groupby(["reason"]).agg(prize_rows=("laureate_prize_id", "count"), unique_laureates=("laureate_id", "nunique"),
                                 examples=("laureate_name", lambda s: "; ".join(sorted(set(s))[:6])))
        .reset_index())


def missing_share(before: pd.DataFrame, after: pd.DataFrame, p4_table: pd.DataFrame) -> pd.DataFrame:
    """% missing per column in the Nobel table before cleaning (Person 2 extract) and after cleaning
    (Person 4). Recomputed here and checked against Person 4's table."""
    rows = []
    for col in after.columns:
        rows.append({
            "column": col,
            "missing_pct_before": round(100 * before[col].isna().mean(), 2) if col in before.columns else None,
            "missing_pct_after": round(100 * after[col].isna().mean(), 2),
        })
    table = pd.DataFrame(rows)
    merged = table.merge(p4_table, on="column", suffixes=("", "_p4"), validate="one_to_one")
    for c in ("missing_pct_before", "missing_pct_after"):
        if not merged[c].fillna(-1).equals(merged[f"{c}_p4"].fillna(-1)):
            raise ValueError(f"Recomputed {c} differs from Person 4's missing_share_before_after.csv")
    table["column_origin"] = ["added_by_person4" if pd.isna(b) else "original" for b in table["missing_pct_before"]]
    return table


def population_before_after(raw: pd.DataFrame, countries: pd.DataFrame, classification: pd.DataFrame, year: str) -> pd.DataFrame:
    """One row per World Bank row in each table with its population in ``year``."""
    cls = classification[["Country Code", "entity_type"]]
    before = raw[["Country Code", "Country Name", year]].merge(cls, on="Country Code", how="left", validate="one_to_one")
    before.insert(0, "table", "before: raw World Bank file")
    after = countries[["Country Code", "Country Name", year]].assign(entity_type="country")
    after.insert(0, "table", "after: aggregates removed")
    out = pd.concat([before, after], ignore_index=True).rename(columns={year: f"population_{year}"})
    out[f"population_{year}"] = pd.to_numeric(out[f"population_{year}"])
    return out


def merge_counts(stats: dict, integrated: pd.DataFrame) -> pd.DataFrame:
    """Main merge = Nobel prize rows x World Bank population on (standardized country, award year)."""
    unmatched = integrated[integrated["population_merge_status"] != "matched"]
    rows = [
        {"side": "matched", "unit": "Nobel prize rows", "status": "matched", "rows": stats["matched_count"]},
        {"side": "only_nobel", "unit": "Nobel prize rows", "status": "all reasons", "rows": stats["unmatched_count"]},
        {"side": "only_world_bank", "unit": "World Bank country-year rows", "status": "no Nobel prize that country-year",
         "rows": stats["wb_rows_unmatched"]},
    ]
    for status, n in unmatched["population_merge_status"].value_counts().sort_index().items():
        rows.append({"side": "only_nobel", "unit": "Nobel prize rows", "status": status, "rows": int(n)})
    rows.append({"side": "matched_world_bank_keys", "unit": "World Bank country-year rows", "status": "used by >=1 prize",
                 "rows": stats["wb_rows_matched"]})
    return pd.DataFrame(rows)


def top_n(rates: pd.DataFrame) -> pd.DataFrame:
    return rates[rates["eligible_for_ranking"]].head(TOP_N).copy()
