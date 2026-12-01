# Data quality report

## Initial profiling before cleaning

Rows use the native grain of each source. Nobel rows are laureates, World Bank rows are countries/economies or aggregates, and Wikipedia rows are display rows in the summary table.

Missing means null or whitespace-only. Duplicate counts report occurrences after the first full-row match. Range fields apply to numeric measures and the Nobel ID. See [all column statistics](initial_column_profile.csv).

| Source | Rows | Columns | Duplicate rows |
| --- | ---: | ---: | ---: |
| nobel | 1028 | 110 | 0 |
| world_bank | 266 | 71 | 0 |
| wikipedia | 83 | 2 | 0 |

### Nobel

Snapshot `20261130T084559389951Z`.

- Repeated laureate IDs beyond first occurrence: 0.
- Laureate records with multiple prizes: 7. Nested prize entries: 1036. Award years: 1901–2026.
- Organization records with orgName.en: 28.
- Birth date strings with year-only or a zero month/day: 23.

| Column | Missing | Missing % | Unique present |
| --- | ---: | ---: | ---: |
| `foundedContinent.en` | 1027 | 99.90 | 1 |
| `foundedCountry.en` | 1027 | 99.90 | 1 |
| `foundedCountry.no` | 1027 | 99.90 | 1 |
| `foundedCountry.se` | 1027 | 99.90 | 1 |
| `foundedCountryNow.en` | 1027 | 99.90 | 1 |
| `foundedCountryNow.no` | 1027 | 99.90 | 1 |
| `foundedCountryNow.se` | 1027 | 99.90 | 1 |
| `familyName.no` | 1022 | 99.42 | 6 |

### World Bank

Snapshot `20261130T084510226363Z`.

- Year columns: 1960–2025 (66).
- Repeated country/economy codes beyond first occurrence: 0.
- Aggregate codes observed: `WLD`, `HIC`, `ARB`.
- Unnamed CSV columns preserved for diagnosis: Unnamed: 70.

| Column | Missing | Missing % | Unique present |
| --- | ---: | ---: | ---: |
| `Unnamed: 70` | 266 | 100.00 | 0 |
| `1960` | 2 | 0.75 | 260 |
| `1961` | 2 | 0.75 | 261 |
| `1962` | 2 | 0.75 | 260 |
| `1963` | 2 | 0.75 | 261 |
| `1964` | 2 | 0.75 | 261 |
| `1965` | 2 | 0.75 | 261 |
| `1966` | 2 | 0.75 | 261 |

### Wikipedia

Snapshot `20261130T084512443764Z`.

- Repeated display country labels beyond first occurrence: 0.
- Count cells with note markers: 5.
- Count cells with ranges: 1.
- Count cells with a parenthetical value: 4.

| Column | Missing | Missing % | Unique present |
| --- | ---: | ---: | ---: |
| `count_as_displayed` | 0 | 0.00 | 26 |
| `country_as_displayed` | 0 | 0.00 | 83 |

![Top eight columns by missing share in each source](figures/role1_initial_missingness.png)

The figure shows the baseline for cleaning. Before/after comparisons use the same row grain and column definitions where possible.
