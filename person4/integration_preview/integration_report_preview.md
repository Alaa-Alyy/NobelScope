# Data Integration Report

Generated (UTC): `2026-12-04T00:35:11.884094+00:00`

## 1. Source Summary

| Source | Input File | Status / Owner | Rows | Columns | Key Fields |
| --- | --- | --- | ---: | ---: | --- |
| Nobel Prize Laureates (Prize Grain) | `person4/outputs/nobel_cleaned.csv` | explicit_input | 1036 | 49 | `laureate_id, laureate_prize_id, country_current, award_year` |
| World Bank Population (SP.POP.TOTL) | `data/raw/world_bank/20261130T084510226363Z/API_SP.POP.TOTL_DS2_en_csv_v2_58181.csv` | interim_adapter_from_person1_raw (waiting for Person 5 population_long.csv) | 14322 | 4 | `country, year, population` |
| Wikipedia Nobel Laureates by Country | `data/interim/wikipedia_country_counts_cleaned.csv` | person3_wikipedia_counts | 83 | 10 | `country, wikipedia_count` |
| Historical Country Mapping | `person4/outputs/historical_country_mapping.csv` | person4_supplied | 129 | 13 | `source_country, name_type, seen_in, nobel_current_rows` |

## 2. Merge Statistics

- **Total Nobel records before merging:** 1036
- **Total Nobel records after merging:** 1036
- **Matched Nobel records (with non-null population):** 697 (67.28%)
- **Unmatched Nobel records retained:** 339
- **World Bank population rows (filtered to economies):** 14322
- **World Bank rows matched to a Nobel record:** 425
- **World Bank rows not matched to any Nobel record:** 13897
- **Wikipedia comparison countries matched in both sources:** 77 (exact: 44, count mismatch: 32, ambiguous Wikipedia range — no numeric comparison: 1)
- **Countries found only in Nobel API data:** 6
- **Countries found only in Wikipedia summary:** 6

### Population Merge Status Breakdown

| Status | Nobel Rows |
| --- | ---: |
| `matched` | 697 |
| `unmatched_country_mismatch` | 1 |
| `unmatched_missing_country` | 3 |
| `unmatched_organization_no_country` | 3 |
| `unmatched_year_out_of_wb_range` | 332 |

## 3. Data Quality Issues Identified

- **Missing `country_current` values:** 6 rows (including 3 organization rows without a country).
- **Organization records:** 31 rows (kept distinct via `laureate_type == 'organization'`).
- **Historical vs current country differences (`country_historical != country_current`):** 114 rows.
- **Invalid or missing Nobel award years:** 0 rows.
- **Invalid World Bank years:** 0 rows.
- **Duplicate population merge keys `(country, year)`:** 0 rows.
- **Missing population values in World Bank series:** 30 country-year cells.
- **Records flagged for manual review (`requires_manual_review`):** 7 rows.
- **World Bank coverage window:** 1960–2025 (Nobel prizes before 1960 or after 2025 cannot match a same-year population).

### Unmatched Standardized Country Names vs World Bank

These `standardized_country` values did not match any World Bank `Country Name` directly (pending Person 4's reviewed `historical_country_mapping.csv` / canonical cross-source table):

`Taiwan`

## 4. Merge Strategy & Counting Methodology

- **Merge Keys:** `(standardized_country [normalized case/whitespace], award_year)` joined to World Bank `(country, year)`. Country alone is insufficient because population changes over time and must align with the prize award year.
- **Country Standardization Logic:** Applies Person 4's `historical_country_mapping.csv` when present. While waiting for Person 4's reviewed mapping, uses Nobel API `countryNow.en` (`country_current`) without fabricating unreviewed historical or cross-source mappings.
- **Join Type & Cardinality:** Left join (`how='left'`, `validate='many_to_one'`) from Nobel laureate-prize records to World Bank country-year rows so zero Nobel rows are ever dropped and no row multiplication can occur.
- **Duplicate Handling:** Population keys are checked for duplicates prior to merging (`detect_duplicate_population_keys`). Strict mode raises immediately if duplicate `(country, year)` keys exist.
- **Unmatched Preservation:** All unmatched Nobel records remain in `integrated_dataset.csv` with explicit `population_merge_status` and `unmatched_reason`, and are also exported to `merge_unmatched_records.csv`.
- **Wikipedia Counting Method:** Our primary comparison count `our_unique_laureates` deduplicates by `(standardized_country, laureate_id)` so multi-prize laureates (e.g., Marie Curie, ICRC) are not double-counted as multiple people, while `our_prize_rows` preserves laureate-prize grain for transparency. Wikipedia is treated as a community-edited comparison source, not ground truth.
- **Ambiguous Wikipedia ranges:** A range such as Taiwan's `1–6` is not a count. It keeps `wikipedia_count` and `difference` empty (NA), stores `wikipedia_range_min`/`wikipedia_range_max`, and is reported as `wikipedia_count_ambiguous_range` instead of a numeric mismatch. Country totals are summed only when every contributing Wikipedia row has a parsed integer.
- **Country names are not yet unified across sources** (e.g. Nobel `USA` vs Wikipedia `United States`); those rows appear as `only_in_our_data` / `only_in_wikipedia` until Person 4's reviewed mapping table exists.

## 5. Integration Validation Checks

| Check | Passed |
| --- | --- |
| `nobel_row_count_preserved` | `True` |
| `no_duplicate_population_keys` | `True` |
| `unmatched_records_retained` | `True` |
| `unmatched_file_matches_count` | `True` |
| `merge_uses_country_and_year` | `True` |
| `matched_populations_positive` | `True` |
| `wikipedia_comparison_non_empty` | `True` |
