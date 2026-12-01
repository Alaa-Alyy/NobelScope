<div align="center">

<!-- Animated Wave Header -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,50:1e3a8a,100:d4af37&height=210&section=header&text=NobelScope&fontSize=64&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Project%204%20%E2%80%A2%20Nobel%20Prizes%20%26%20Laureates%20Data%20Wrangling%20Pipeline&descAlignY=62&descSize=17" width="100%" alt="NobelScope Animated Header" />

<!-- Animated Typing Subtitle -->
<a href="https://github.com/Alaa-Alyy/NobelScope">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=21&duration=3000&pause=900&color=D4AF37&center=true&vCenter=true&width=780&lines=Project+4+%E2%80%94+Nobel+Prizes+%26+Laureates+Dataset;1%2C028+Laureates+%E2%86%92+1%2C036+Laureate-Prize+Records;Nobel+API+v2.1+%2B+World+Bank+SP.POP.TOTL+%2B+Wikipedia;End-to-End+Reproducible+Data+Wrangling+Pipeline" alt="Typing SVG" />
</a>

<br/>

<!-- Tech & Status Badges -->
![Project](https://img.shields.io/badge/Data%20Wrangling-Project%204-D4AF37?style=for-the-badge&logo=bookstack&logoColor=0f172a)
![Python](https://img.shields.io/badge/Python-3.10%2B-1E3A8A?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.2.3-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Nobel API](https://img.shields.io/badge/Nobel%20API-v2.1-C9A227?style=for-the-badge)
![Tests](https://img.shields.io/badge/Person%202%20Tests-13%2F13%20Passing-16A34A?style=for-the-badge&logo=pytest&logoColor=white)
![Raw Integrity](https://img.shields.io/badge/SHA--256%20Manifest-17%2F17%20Verified-0EA5E9?style=for-the-badge)

</div>

---

## 1. Question

> **How do Nobel laureate awards (`1901–2026`) vary by current birth/founding country, award category, gender, age at award, and prize share?**  
> **How do per-country laureate counts compare against national population (`SP.POP.TOTL`) and Wikipedia's country attribution table?**

---

## 2. Pipeline Architecture

```mermaid
flowchart LR
    A["1. Discovery & Profiling<br/>(Person 1 · Yasmin)"]:::done --> B["2. Nobel API & Integration<br/>(Person 2 · Omnya)"]:::done
    B --> C["3. Wikipedia Scraping & Text<br/>(Person 3 · Aya)"]:::next
    C --> D["4. Cleaning & Country Mapping<br/>(Person 4 · Malak Adel)"]:::pending
    D --> E["5. Dates, Reshaping & 6 Figures<br/>(Person 5 · Rahma)"]:::pending
    E --> F["6. Validation & Publishing<br/>(Person 6 · Malak)"]:::pending

    classDef done fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#052e16;
    classDef next fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#422006;
    classDef pending fill:#e0f2fe,stroke:#0284c7,stroke-width:2px,color:#082f49;
```

> [!NOTE]
> **Raw is Sacred:** All raw snapshots under `data/raw/` are immutable and verified by SHA-256 checksums in [`data/raw/MANIFEST.csv`](data/raw/MANIFEST.csv). Downstream stages read verified snapshots offline and write derived artifacts to `data/interim/`, `data/rejected/`, and `data/final/`.

---

## 3. Data Sources & Built-in Defects

| Source | Official Link | Coverage & Native Grain | Built-in Data Defects | Snapshot Status |
| :--- | :--- | :--- | :--- | :--- |
| **Nobel Prize API v2.1** | [`api.nobelprize.org/2.1/laureates`](https://api.nobelprize.org/2.1/laureates) | `1,028` laureates / `1,036` prizes (`1901–2026`) | Nested JSON arrays, multi-prize laureates (`7`), organizations mixed with individuals (`28`), historical vs. current country names (`113` diffs), partial birth dates (`23` `YYYY-00-00`) | ![Verified](https://img.shields.io/badge/11%20JSON%20Pages-Verified-16A34A?style=flat-square) |
| **World Bank Population** | [`SP.POP.TOTL`](https://data.worldbank.org/indicator/SP.POP.TOTL) | `266` economies/aggregates × `66` years (`1960–2025`) | `4` pre-header metadata lines, trailing `Unnamed: 70` column, wide year columns, `49` regional/income aggregates mixed with countries | ![Verified](https://img.shields.io/badge/4%20Archive%20Files-Verified-16A34A?style=flat-square) |
| **Wikipedia Country Counts** | [`List of Nobel laureates by country`](https://en.wikipedia.org/wiki/List_of_Nobel_laureates_by_country) | `83` summary rows | Footnote markers (`[ Note 1 ]`), numeric ranges (`1–6`), parenthetical counts, cross-listed laureates across multiple countries | ![Cached](https://img.shields.io/badge/HTML%20%2B%20robots.txt-Cached-16A34A?style=flat-square) |

See [`reports/source_evaluation.md`](reports/source_evaluation.md) and [`reports/data_quality_report.md`](reports/data_quality_report.md) for full baseline diagnostics.

---

## 4. How to Run

Run all commands from the repository root using **Python 3.10+**:

### Installation
```powershell
python -m pip install -r requirements.txt
```

### Stage 1 — Verify Raw Snapshots & Baseline Profiling (Person 1)
```powershell
# Verify SHA-256 hashes & byte sizes of all 17 raw files
python -m src.role1 verify

# Regenerate baseline quality report & missingness figure offline
python -m src.pipeline
```

<details>
<summary>Optional: Re-capture raw sources from live endpoints (Person 1)</summary>

```powershell
$env:NOBEL_WIKI_CONTACT = 'your-project-contact@example.com'
python -m src.role1 capture
python -m src.role1 sample
```

</details>

### Stage 2 — Nobel API Extraction, Transformation & Integration (Person 2)
```powershell
# 1. Offline Nobel API extraction (reuses Person 1's verified 11 JSON pages)
python -m src.api_fetch --offline

# 2. Unpack nested JSON into one-row-per-laureate-prize CSV (1,036 rows)
python -m src.nobel_api_transform

# 3. Merge with World Bank population & compare with Wikipedia country counts
python -m src.integration

# 4. Run Person 2 unit & integration test suite (13 tests)
python -m pytest -v
```

<details>
<summary>Optional: Live API mode, 10-record sample, and teammate input overrides (Person 2)</summary>

```powershell
# Live paginated API capture or 10-record sample check
python -m src.api_fetch --live
python -m src.api_fetch --sample

# Explicit overrides once Person 3 / Person 4 / Person 5 outputs are ready
python -m src.integration `
  --nobel-input data/interim/nobel_cleaned.csv `
  --mapping-input data/interim/historical_country_mapping.csv `
  --population-input data/interim/population_long.csv `
  --wikipedia-input data/interim/wikipedia_country_counts.csv
```

</details>

---

## 5. Row Counts & Reconciliation

| Dataset / Artifact | Grain | Rows | Columns | Notes |
| :--- | :--- | ---: | ---: | :--- |
| **Raw Nobel API** (`laureates_0001..0011.json`) | 1 row per laureate | `1,028` | `110` | `1,000` individuals + `28` organizations |
| **Extracted Nobel** (`data/interim/nobel_api_extracted.csv`) | 1 row per **laureate-prize** | `1,036` | `45` | `7` multi-prize laureates (`+8` prize rows preserved) |
| **Raw World Bank** (`API_SP.POP.TOTL_*.csv`) | 1 row per economy/aggregate | `266` | `71` | Wide format (`1960–2025` + `Unnamed: 70`) |
| **World Bank Long Adapter** (inside `src/integration.py`) | 1 row per economy-year | `14,322` | `4` | `217` non-aggregate economies × `66` years (`49` aggregates removed) |
| **Raw Wikipedia Table** (`laureates_by_country.html`) | 1 row per displayed country | `83` | `2` | Includes footnote markers & ranges |
| **Integrated Dataset** (`data/interim/integrated_dataset.csv`) | 1 row per **laureate-prize** | `1,036` | `53` | `381` matched to population (`36.78%`), `655` unmatched **retained** |
| **Unmatched Log** (`data/interim/merge_unmatched_records.csv`) | Non-matched Nobel rows | `655` | `54` | `416` flagged `requires_manual_review` |
| **Country Comparison** (`data/interim/country_comparison.csv`) | 1 row per country | `97` | `11` | `42` exact, `30` mismatch, `14` Nobel-only, `11` Wiki-only |

> [!IMPORTANT]
> **Grain Guarantee:** The dataset maintains **one row per laureate-prize record** (`1,036` rows). Multi-prize laureates such as **Marie Curie** (`2` prizes), **John Bardeen** (`2`), **Linus Pauling** (`2`), **Frederick Sanger** (`2`), **K. Barry Sharpless** (`2`), **ICRC** (`3`), and **UNHCR** (`2`) are never collapsed during prize extraction, while Wikipedia comparison separately deduplicates `laureate_id` per country (`our_unique_laureates`).

---

## 6. Key Wrangling & Integration Decisions

1. **Preserve Raw Snapshots with SHA-256 Manifest (`src/raw_snapshots.py`):** Every raw file in `data/raw/` is hash-verified before offline extraction or profiling (`17/17` verified).
2. **Skip 4 World Bank Metadata Lines (`skiprows=4`):** Prevents pandas from misinferring column headers and types on `API_SP.POP.TOTL_*.csv`.
3. **One Row per Laureate-Prize (`src/nobel_api_transform.py`):** Unpacks `nobelPrizes[]` with composite traceability ID `laureate_prize_id = {laureate_id}_{prize_id}` (`1,028` → `1,036` rows).
4. **Separate Individuals vs. Organizations (`laureate_type`):** Classifies `28` organizations (`31` prize rows) separately from `1,000` individuals (`1,005` prize rows) and handles both `founded.place.countryNow` and top-level `foundedCountryNow` (`id=925`).
5. **Time-Aligned Population Join (`(standardized_country, award_year)`):** Uses left join (`validate="many_to_one"`) with pre-merge duplicate key detection (`detect_duplicate_population_keys`), never joining on country name alone.
6. **Zero Silent Drops (`merge_unmatched_records.csv`):** All `655` unmatched records remain in `integrated_dataset.csv` with explicit `population_merge_status` and `unmatched_reason`.
7. **No Unreviewed Country Fabrication:** Until Person 4 supplies `historical_country_mapping.csv`, `integration.py` relies strictly on Nobel API `countryNow` and documents all `20` naming mismatches (`USA` vs. `United States`, `Egypt` vs. `Egypt, Arab Rep.`, etc.) transparently in [`reports/integration_report.md`](reports/integration_report.md).

---

## 7. Figures

- **Baseline Missingness (Person 1):** [`reports/figures/role1_initial_missingness.png`](reports/figures/role1_initial_missingness.png) — highlights the top missing columns per source before cleaning.
- **Planned Project 4 Figures (Person 5 — Pending):**
  1. `01_laureates_per_decade_category.png` — Laureates per decade by category *(grouped bars)*
  2. `02_age_at_award_by_category.png` — Age at award by category *(box plots)*
  3. `03_top15_countries_per10m.png` — Top 15 countries by laureates per 10 million people *(horizontal bars)*
  4. `04_missing_share_before_after.png` — Share of missing values per column before/after cleaning *(horizontal bars)*
  5. `05_numeric_before_after_cleaning.png` — Key numeric column before/after cleaning *(histogram/box plot)*
  6. `06_matched_vs_only_one_source.png` — Rows matched vs. single-source rows in main merge *(bar chart)*

---

## 8. Known Limitations

- **Temporal Coverage Gap:** Nobel prizes span `1901–2026`, whereas World Bank `SP.POP.TOTL` covers `1960–2025` (`239` matched-country rows and `93` unmatched-country rows fall outside `1960–2025`).
- **Pending Cross-Source Country Mapping:** `20` Nobel `countryNow` labels (e.g., `USA`, `Russia`, `Egypt`, `South Korea`, `Czech Republic`, `the Netherlands`) differ from World Bank/Wikipedia naming and await Person 4's reviewed `historical_country_mapping.csv`.
- **Attribution Rule Differences:** Nobel API assigns `countryNow` by birthplace/founding place, whereas Wikipedia cross-lists laureates by citizenship, residence, or institutional affiliation.
- **Organizations & Partial Dates:** `3` organizations have no country in the Nobel API, and `23` laureates have partial birth dates (`YYYY-00-00`).
- **Team Analysis Parameter:** Instructor's team-specific parameter (`team_date_range` in `config.yaml`) is currently `null` and will be applied once finalized.

---

## 9. Team Roles & Ownership

| Role | Lead | Responsibilities | Key Owned Files | Status |
| :---: | :--- | :--- | :--- | :---: |
| **1** | **Aya** | Source evaluation, raw snapshots, SHA-256 manifest, readers, baseline profiling | `src/file_readers.py`, `src/raw_snapshots.py`, `src/profiling.py`, `src/role1.py`, `data/raw/MANIFEST.csv`, `reports/source_evaluation.md`, `reports/data_quality_report.md` | ![Complete](https://img.shields.io/badge/COMPLETE-16A34A?style=flat-square) |
| **2** | **Omnya** | Nobel API v2.1 client, pagination/retries, laureate-prize transformation, WB & Wikipedia integration, tests | `src/api_fetch.py`, `src/nobel_api_transform.py`, `src/integration.py`, `tests/test_person2_api_and_integration.py`, `data/interim/nobel_api_extracted.csv`, `integrated_dataset.csv`, `country_comparison.csv`, `merge_unmatched_records.csv`, `reports/api_extraction_report.md`, `reports/integration_report.md` | ![Complete](https://img.shields.io/badge/COMPLETE-16A34A?style=flat-square) |
| **3** | **Yasmin** | Ethical Wikipedia scraping (`robots.txt` + cache), motivation keywords, regex features | `wikipedia_scraper.py`, `text_processing.py`, `regex_features.py`, `wikipedia_country_counts.csv`, `reports/scraping_text_report.md` | ![Next](https://img.shields.io/badge/NEXT-EAB308?style=flat-square) |
| **4** | **Malak Adel** | Missing-value policy, deduplication, fuzzy matching, reviewed historical mapping, change log | `cleaning.py`, `deduplication.py`, `fuzzy_matching.py`, `historical_country_mapping.csv`, `nobel_cleaned.csv`, `change_log.csv`, `rejected_rows.csv` | ![Pending](https://img.shields.io/badge/PENDING-0284C7?style=flat-square) |
| **5** | **Rahma** | Date parsing & partial birth dates, age at award, WB wide-to-long reshaping, 6 figures | `dates.py`, `transformations.py`, `aggregation.py`, `population_long.csv`, `nobel_transformed.csv`, `reports/figures/01..06_*.png` | ![Pending](https://img.shields.io/badge/PENDING-0284C7?style=flat-square) |
| **6** | **Malak** | Validation checks, centralized logging/config, one-command pipeline, schedule, final dataset | `validation.py`, `logging_config.py`, `src/pipeline.py`, `data/final/nobel_final.csv`, `data_dictionary.csv`, `reports/validation_report.md` | ![Pending](https://img.shields.io/badge/PENDING-0284C7?style=flat-square) |

<details>
<summary>Handoff Notes for Person 3 (Aya — Scraping & Text Lead)</summary>

- **Cached Wikipedia HTML & `robots.txt`:** `data/raw/wikipedia/20261130T084512443764Z/laureates_by_country.html` (also readable via `src.file_readers.read_wikipedia_summary`).
- **Nobel Motivation & Country Fields:** `data/interim/nobel_api_extracted.csv` (`prize_motivation`, `prize_top_motivation`, `country_historical`, `country_current`).
- **Expected Output for Person 2:** Save cleaned table to `data/interim/wikipedia_country_counts.csv`; re-running `python -m src.integration` will consume it automatically.

</details>

---

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:d4af37,50:1e3a8a,100:0f172a&height=100&section=footer" width="100%" alt="NobelScope Footer" />

</div>
