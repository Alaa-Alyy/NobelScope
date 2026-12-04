# Person 5 — Dates & Transformation Lead

Date parsing and age at award, population reshaping (wide → long), aggregations, and the six required figures with their data tables and notes. All Person 5 code, tests, figures, outputs and documentation are in this folder; the handoff copies and teammates' files are only read.

## Run

Run from the folder that **contains** `person5/` — the team repository root, or the handoff folder (`project/` locally). `person5` finds the project root with `src/` and `config.yaml` by itself.

```bash
pip install -r requirements.txt                 # from the project root
python -m person5.run                           # writes person5/outputs/ and person5/logs/
python -m pytest person5/tests                  # 30 tests; runs the stage in a temp folder
```

`--out-dir <folder>` writes outputs elsewhere. No network access. Inputs are verified before every run and the run stops if one changed.

### Layouts (detected in [`settings.py`](settings.py))

| Layout | Where `person5/` is | Inputs | Verification |
|---|---|---|---|
| `repository` | repo root, next to `person4/`, `data/`, `src/` | `person4/*.csv`, `data/interim/nobel_api_extracted.csv`, `data/interim/wikipedia_country_counts_cleaned.csv`, latest World Bank file in `data/raw/` | `data/raw/MANIFEST.csv` (all raw files) |
| `handoff` | handoff folder, next to `person1_to_3/`, `person4/` | the handoff copies listed below | `handoff_manifest.csv` (every input) |

On Windows clones, raw files must keep their exact bytes for the MANIFEST check: clone with `git clone -c core.autocrlf=false …` (Git's default `autocrlf=true` adds CR to text files and the hashes no longer match).

## Inputs (handoff layout; paths relative to the handoff folder — in the repository the same files are in `person4/`, `data/interim/`, `data/raw/`)

| Input | Used for |
|---|---|
| [`person4/nobel_cleaned.csv`](../person4/nobel_cleaned.csv) | **Starting point**: dates, ages, decades, figures 1–3, main merge |
| [`person4/world_bank_population_countries_wide.csv`](../person4/world_bank_population_countries_wide.csv) | `population_long.csv`; figure 5 "after" |
| [`person1_to_3/world_bank_population_raw_snapshot.csv`](../person1_to_3/world_bank_population_raw_snapshot.csv) | Figure 5 "before" (read with `skiprows=4`) |
| [`person4/world_bank_entity_classification.csv`](../person4/world_bank_entity_classification.csv) | Labels totals in figure 5 |
| [`person4/historical_country_mapping.csv`](../person4/historical_country_mapping.csv) | Merge key (standardized country) |
| [`person1_to_3/nobel_api_extracted.csv`](../person1_to_3/nobel_api_extracted.csv) + [`person4/missing_share_before_after.csv`](../person4/missing_share_before_after.csv) | Figure 4 (recomputed and checked equal) |
| [`person1_to_3/wikipedia_country_counts_cleaned.csv`](../person1_to_3/wikipedia_country_counts_cleaned.csv) | Wikipedia comparison in the merge run (saved snapshot) |
| Code at original paths: `src/integration.py`, `src/api_fetch.py`, `config.yaml` | Person 2's merge, UTC logger, config (unchanged) |

## Outputs (`outputs/`)

| File | Content | Used by Person 6 for |
|---|---|---|
| [`nobel_transformed.csv`](outputs/nobel_transformed.csv) | 1,036 prize rows: all `nobel_cleaned` columns unchanged + `*_date_iso`, `*_date_precision` (birth, death, founded, award), `award_date_note`, `age_at_award`, `age_at_award_min`, `age_at_award_max`, `age_status`, `age_basis`, `age_flag`, `award_decade`, `award_decade_label`, `is_individual` | Final dataset base, validation (age > 0) |
| [`date_parsing_issues.csv`](outputs/date_parsing_issues.csv) | Every partial / missing / contradicting date with its handling | "invalid dates logged" |
| [`population_long.csv`](outputs/population_long.csv) | `country`, `country_code`, `year`, `population`, `region`, `income_group`; 217 × 66 = 14,322 rows; read by `src.integration --population-input` | Merge input, `config.yaml` `teammate_inputs.population_long_csv` |
| [`figures/`](outputs/figures/) | `01_…` – `06_…` PNGs | `reports/figures/` |
| [`tables/`](outputs/tables/) | The exact data each figure is drawn from (one or more CSV per figure) | Checking numbers |
| [`visualization_notes.md`](outputs/visualization_notes.md) | One finding under each figure (computed) | `reports/visualization_notes.md` |
| [`transformation_visualization_report.md`](outputs/transformation_visualization_report.md) | Full decisions and numbers | README sections |
| [`integration_run/`](outputs/integration_run/) | Person 2's unchanged merge run with Person 4 + Person 5 inputs (697 / 1,036 matched) | Evidence for figure 6 and the final merge |

## Definitions

- **Date formats:** explicit `YYYY-MM-DD`; `00` = unknown part → precision `year` / `month`; impossible dates → `invalid` (0 found). Dates have no time of day, so **no UTC conversion** is applied (documented decision); log timestamps are UTC.
- **Award date for age:** `date_awarded` if its year is `award_year` or the next year (46 reserved prizes awarded the following year). Economic Sciences 2022 (3 rows) has `date_awarded` 2011-10-10 in the source → not used, age from the award year, `approximate`.
- **Age at award:** `exact` (979) = completed years between full dates; `approximate` (26) = award year − birth year, with min/max range (±1); `not_applicable` (31 organizations). No person lacks a birth year. Range 17–97.
- **Decade:** ⌊award_year / 10⌋ × 10 (from `award_year`, not `date_awarded`).
- **Fig 1 laureates per decade by category:** count of prize rows (one laureate × one prize, organizations included).
- **Fig 2 age by category:** people with an exact or approximate age (1,005 rows).
- **Fig 3 laureates per 10 million:** country = Person 4's `country_iso3` (current birth/founding country); numerator = unique laureates 1901–2026 (people + organizations; multi-prize counted once); denominator = **2025** population (same year for all countries); only countries with ≥ 1 million people ranked; Taiwan (no World Bank population) and 6 rows without a country excluded (`tables/fig3_rate_exclusions.csv`).
- **Fig 4 missing share:** % empty per column, Person 2 extract vs Person 4 cleaned table; columns without missing values omitted.
- **Fig 5 main numeric column:** World Bank population **2025**, raw file (266 rows, 265 with a value, 48 totals among them) vs countries only (217). The difference comes only from removing the 49 total/unclassified rows; no country value changes (tested).
- **Fig 6 main merge:** Nobel prize rows × population on (standardized country, award year), `many_to_one`; matched 697, only Nobel 339 (332 outside 1960–2025, 3+3 without country, 1 Taiwan), only World Bank 13,897 country-years.

## Decisions Person 6 needs

1. **Wiring:** run this stage after Person 4 in the one-command pipeline; set `config.yaml` `teammate_inputs.population_long_csv` (or pass `--population-input`) and copy figures/notes to `reports/`.
2. **UTC:** dates stay calendar dates (no time to convert); state it in the README next to the assignment's UTC rule.
3. **Validation:** `age_at_award > 0` for all computed ages; approximate ages identified by `age_status`; ages need not exist for organizations.
4. **Constants** in [`settings.py`](settings.py): rate population year 2025, ranking threshold 1,000,000 people, figure 5 year 2025.
5. **Open (team):** the contradicting `date_awarded` of Economic Sciences 2022 is kept as published; prizes before 1960 and in 2026 have no same-year population; Personal twist and Git are deferred.

## Code

| Module | Responsibility |
|---|---|
| [`run.py`](run.py) | Entry point: verifies inputs, runs all steps, writes outputs, notes and report |
| [`dates.py`](dates.py) | Explicit partial-date parsing, award reference date, age with precision |
| [`transformations.py`](transformations.py) | Derived Nobel columns; population wide → long and its checks |
| [`aggregation.py`](aggregation.py) | Tables behind each figure |
| [`figures.py`](figures.py) | The six figures (pandas plotting) |
| [`settings.py`](settings.py) | Paths and constants |
