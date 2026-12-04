"""Reshaping and derived columns (Person 5).

* ``transform_nobel``: one row per prize kept; adds parsed dates, precision, age at award and decade.
* ``population_to_long``: World Bank countries file from one column per year to one row per
  (country, year), in the column names Person 2's ``src.integration.load_population_input`` reads.
"""
from __future__ import annotations

import re

import pandas as pd

from .dates import age_at_award, award_reference, parse_partial_date
from .settings import AGE_FLAG_MAX, AGE_FLAG_MIN

DATE_FIELDS = {"birth_date": "birth", "death_date": "death", "founded_date": "founded"}


def transform_nobel(cleaned: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (nobel_transformed, date_issues). ``cleaned`` must be read with dtype=str."""
    out = cleaned.copy()
    issues = []
    derived = {c: [] for c in (
        "birth_date_iso", "birth_date_precision", "death_date_iso", "death_date_precision",
        "founded_date_iso", "founded_date_precision", "award_date_iso", "award_date_precision",
        "award_date_note", "age_at_award", "age_at_award_min", "age_at_award_max", "age_status", "age_basis",
        "age_flag",
    )}

    for _, row in cleaned.iterrows():
        rid = row["laureate_prize_id"]
        parsed = {}
        for field, prefix in DATE_FIELDS.items():
            p = parse_partial_date(row[field])
            parsed[prefix] = p
            derived[f"{prefix}_date_iso"].append(p.iso)
            derived[f"{prefix}_date_precision"].append(p.precision)
            if p.precision in ("year", "month", "invalid"):
                handling = {
                    "year": "kept as year; age approximate (range of 1 year)" if prefix == "birth" else "kept as year",
                    "month": "kept as year-month; age approximate" if prefix == "birth" else "kept as year-month",
                    "invalid": "set to empty; age not computable" if prefix == "birth" else "set to empty",
                }[p.precision]
                issues.append({"laureate_prize_id": rid, "field": field, "raw_value": p.raw,
                               "precision": p.precision, "issue": p.issue, "handling": handling})
            elif p.precision == "missing" and field == "birth_date" and row["laureate_type"] == "individual":
                issues.append({"laureate_prize_id": rid, "field": field, "raw_value": None, "precision": "missing",
                               "issue": "person without birth date", "handling": "age not computable"})

        ref, note = award_reference(row["date_awarded"], row["award_year"])
        derived["award_date_iso"].append(ref.iso)
        derived["award_date_precision"].append(ref.precision)
        derived["award_date_note"].append(note)
        if note:
            contradicted = ref.precision != "day"
            issues.append({"laureate_prize_id": rid, "field": "date_awarded", "raw_value": row["date_awarded"],
                           "precision": ref.precision if contradicted else "day",
                           "issue": note,
                           "handling": ("not used; age uses award_year only (approximate)" if contradicted
                                        else "used as the award date; decade still uses award_year")})

        age = age_at_award(parsed["birth"], ref, row["laureate_type"])
        for key, value in age.items():
            derived[key].append(value)
        a = age["age_at_award"]
        derived["age_flag"].append(
            None if a is None else (f"below {AGE_FLAG_MIN}" if a < AGE_FLAG_MIN else (f"above {AGE_FLAG_MAX}" if a > AGE_FLAG_MAX else None))
        )

    for key, values in derived.items():
        out[key] = values
    for col in ("age_at_award", "age_at_award_min", "age_at_award_max"):
        out[col] = pd.array(out[col], dtype="Int64")

    award_year = out["award_year"].astype(int)
    out["award_decade"] = (award_year // 10) * 10
    out["award_decade_label"] = out["award_decade"].astype(str) + "s"
    out["is_individual"] = out["laureate_type"].eq("individual")
    return out, pd.DataFrame(issues, columns=["laureate_prize_id", "field", "raw_value", "precision", "issue", "handling"])


def population_to_long(wide: pd.DataFrame) -> pd.DataFrame:
    """Wide (one column per year) -> long (one row per country and year). ``wide`` read with dtype=str
    so population values are carried over exactly; missing cells stay empty (not dropped, not filled)."""
    years = [c for c in wide.columns if re.fullmatch(r"\d{4}", str(c))]
    long = wide.melt(
        id_vars=["Country Name", "Country Code", "Region", "IncomeGroup"],
        value_vars=years, var_name="year", value_name="population",
    ).rename(columns={"Country Name": "country", "Country Code": "country_code",
                      "Region": "region", "IncomeGroup": "income_group"})
    long["year"] = long["year"].astype(int)
    long = long.sort_values(["country_code", "year"]).reset_index(drop=True)
    return long[["country", "country_code", "year", "population", "region", "income_group"]]


def check_population_long(wide: pd.DataFrame, long: pd.DataFrame) -> dict[str, object]:
    years = [c for c in wide.columns if re.fullmatch(r"\d{4}", str(c))]
    back = long.pivot(index="country_code", columns="year", values="population")
    back.columns = [str(c) for c in back.columns]
    original = wide.set_index("Country Code")[years]
    same_values = back.loc[original.index, years].fillna("<NA>").equals(original.fillna("<NA>"))
    return {
        "rows": len(long),
        "expected_rows": len(wide) * len(years),
        "countries": long["country_code"].nunique(),
        "years": f"{min(years)}-{max(years)}",
        "duplicate_country_year_keys": int(long.duplicated(["country_code", "year"]).sum()),
        "duplicate_country_name_year_keys": int(long.duplicated(["country", "year"]).sum()),
        "values_identical_to_wide_input": bool(same_values),
        "missing_population_cells": int(long["population"].isna().sum()),
    }
