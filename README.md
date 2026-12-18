<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0A1A33,35:14305A,70:1C3F73,100:E3C16F&height=330&section=header&text=NobelScope&fontSize=92&fontColor=FBF7EE&fontAlignY=42&animation=fadeIn&desc=DATA%20WRANGLING%20%E2%80%A2%20NOBEL%20PRIZE%20ANALYTICS&descSize=17&descAlignY=66&descColor=E3C16F" width="100%"/>

<br/>

<img src="https://img.shields.io/badge/PYTHON-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
<img src="https://img.shields.io/badge/DATA%20WRANGLING-1C3F73?style=for-the-badge"/>
<img src="https://img.shields.io/badge/API%20INTEGRATION-B8902F?style=for-the-badge"/>
<img src="https://img.shields.io/badge/TEAM%20PROJECT-7A1F2B?style=for-the-badge"/>

<br/><br/>

<a href="#-01--the-question"><img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&duration=3200&pause=900&color=F1D98B&center=true&vCenter=true&width=760&height=60&lines=From+1901+to+2026;Collect+%C2%B7+Clean+%C2%B7+Integrate+%C2%B7+Validate+%C2%B7+Publish;125%2B+years+of+Nobel+Prize+history;1%2C036+prize-level+records%2C+one+row+each;3+sources+%E2%86%92+1+validated+dataset;Turning+historical+data+into+discovery" alt="NobelScope typing animation"/></a>

<br/>

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `01` — The Question

**NobelScope** is a collaborative **Data Wrangling project** exploring Nobel Prize laureates and awards from **1901 to 2026**.

We combine three independent sources into one validated dataset to answer:

> Which countries, categories and demographics are most represented among Nobel laureates,
> how has that changed over time, and how well does population explain a country's share of prizes?

<table>
<tr>
<td width="50%" valign="top">

#### 🌍 Country analysis
Which countries have the greatest Nobel representation, including relative to population size?

</td>
<td width="50%" valign="top">

#### 📚 Categories & decades
How are awards distributed across prize categories, and how has that mix shifted decade by decade?

</td>
</tr>
<tr>
<td width="50%" valign="top">

#### 🎂 Age at award
How old are laureates when they win, and does that differ by category?

</td>
<td width="50%" valign="top">

#### 🔗 Source agreement
Where do the Nobel API, Wikipedia and World Bank agree or disagree, and why?

</td>
</tr>
</table>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `02` — Data Sources

<div align="center">

| | Source | Role | URL |
|:-:|:--|:--|:--|
| 🏆 | **Nobel Prize API** | Official laureates and prize records (1901-2026) | `api.nobelprize.org/2.1/laureates` |
| 🌐 | **Wikipedia** | Country-level Nobel attribution, for cross-checking | `en.wikipedia.org/wiki/List_of_Nobel_laureates_by_country` |
| 📊 | **World Bank** | Total population by country and year (1960-2025) | `api.worldbank.org/.../SP.POP.TOTL` |

</div>

Every raw file is captured once as a dated snapshot under `data/raw/`, hashed with SHA-256, and
recorded in `data/raw/MANIFEST.csv`. Every later stage re-verifies that hash before reading the
file, so a corrupted or edited raw file is caught immediately instead of silently propagating.

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `03` — Pipeline Architecture

<div align="center">

<img src="https://img.shields.io/badge/01-Discovery-0B1F3A?style=for-the-badge"/>
<img src="https://img.shields.io/badge/02-Extraction-14305A?style=for-the-badge"/>
<img src="https://img.shields.io/badge/03-Transformation-1C3F73?style=for-the-badge"/>

<br/>

<img src="https://img.shields.io/badge/04-Cleaning-1C3F73?style=for-the-badge"/>
<img src="https://img.shields.io/badge/05-Integration-8C6A1C?style=for-the-badge"/>
<img src="https://img.shields.io/badge/06-Validation%20%26%20Publishing-B8902F?style=for-the-badge"/>

</div>

<br/>

```mermaid
flowchart LR
    A([Data Discovery]):::start --> B[Nobel API]:::source
    A --> C[World Bank]:::source
    A --> D[Wikipedia]:::source

    B --> E[Extraction &<br/>Transformation]:::process
    D --> F2[Scraping &<br/>Text Processing]:::process
    C --> G2[Cleaning &<br/>Country Mapping]:::process
    E --> G2
    F2 --> G2

    G2 --> H2[Dates, Reshaping<br/>& Figures]:::process
    H2 --> I2[Integration]:::core
    I2 --> J2[Validation]:::core
    J2 --> K2([Publishing]):::done

    classDef start fill:#0B1F3A,stroke:#B8902F,color:#FBF7EE,stroke-width:2px
    classDef source fill:#1C3F73,stroke:#8FB0E6,color:#FBF7EE
    classDef process fill:#4338CA,stroke:#E3C16F,color:#FBF7EE
    classDef core fill:#8C6A1C,stroke:#F1D98B,color:#FBF7EE
    classDef done fill:#B8902F,stroke:#E3C16F,color:#FBF7EE,stroke-width:2px
```

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `04` — How To Run

**1. Clone the repository and install dependencies**

```bash
git clone <repository-url>
cd NobelScope
python -m pip install -r requirements.txt
```

**2. Run the whole pipeline with one command**

```bash
python -m src.pipeline
```

This runs every stage in order - extraction, transformation, scraping, cleaning,
transformation/figures, integration, validation, publishing - offline, against the
raw snapshots already committed to `data/raw/`. It writes `data/final/nobel_final.csv`
only if every validation check passes, and logs every step (UTC) to `logs/pipeline.log`.

**Optional: run one stage at a time**

```bash
python -m src.api_fetch --offline         # Person 2: API extraction
python -m src.nobel_api_transform         # Person 2: transform to prize-level CSV
python -m src.person3                     # Person 3: Wikipedia scrape + text features
python -m person4.cleaning                # Person 4: cleaning & country mapping
python -m person5.run                     # Person 5: dates, reshaping & figures
python -m src.integration                 # Person 2/6: integration
python -m src.validation                  # Person 6: validation checks
python -m src.publish                     # Person 6: final CSV + data dictionary
python -m pytest -q                       # run the test suite (65 tests)
```

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `05` — Row Counts Across The Pipeline

<div align="center">

| Stage | File | Rows | Notes |
|:--|:--|--:|:--|
| Raw — Nobel API | `data/raw/nobel/**/laureates_*.json` | 1,028 laureates | Unique people/organizations |
| Extracted — Nobel, prize level | `data/interim/nobel_api_extracted.csv` | 1,036 | One row per prize; multi-prize laureates expand |
| Raw — Wikipedia | `data/raw/wikipedia/**/laureates_by_country.html` | 83 countries | Country summary table |
| Raw — World Bank | `data/raw/world_bank/**/API_SP.POP.TOTL_*.csv` | 266 rows | Includes regional/income aggregates |
| Cleaned — World Bank (countries only) | `person4/world_bank_population_countries_wide.csv` | 217 | 49 rows rejected (not real countries) |
| Cleaned — Nobel | `person4/nobel_cleaned.csv` | 1,036 | Row count preserved, no rows dropped |
| Integrated | `data/interim/integrated_dataset.csv` | 1,036 | 697 matched to population (67.3%), 339 retained unmatched |
| **Final, published** | `data/final/nobel_final.csv` | **1,036** | One row per prize, 42 columns, all 12 validation checks passed |

</div>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `06` — Key Cleaning Decisions

- **No imputation.** Missing values are documented (`person4/missing_value_policy.csv`), never guessed at.
- **One row per laureate-prize**, preserved end to end — a laureate with 2 prizes gets 2 rows.
- **Historical country mapping:** a country that no longer exists under that name (e.g. a laureate
  born in a historical state) is mapped to its current-day equivalent per record, using
  `person4/historical_country_mapping.csv`. Ambiguous historical splits (no single current successor)
  are flagged for manual review rather than guessed.
- **Fuzzy country-name matching** (`person4/fuzzy_matching.py`) only *suggests* candidate matches above
  a 0.85 similarity threshold; a human-reviewed decisions file (`person4/review/country_review_decisions.csv`)
  is what actually authorizes an alias, so no country gets silently renamed by a string-similarity score alone.
- **World Bank aggregates are rejected, not merged as countries:** 49 rows such as "World", "Africa Eastern
  and Southern" or income-group totals are excluded from the population lookup — they are not countries
  and would otherwise look like a huge, wrong population match.
- **Wikipedia counts are compared, not merged in:** Wikipedia's per-country laureate counts use a different
  attribution rule (multi-country/residence) than the Nobel API's birth/founding country, so they are kept
  as a side-by-side comparison (`data/interim/country_comparison.csv`), not blended into the main record.
- **Ambiguous source values are flagged, not resolved automatically:** Wikipedia shows Taiwan's count as a
  range ("1-6"), not a number — it is labeled `ambiguous_wikipedia_range` rather than picking either end.
- **Unmatched rows are retained, not dropped:** a Nobel record with no population match (e.g. awarded
  before the World Bank's 1960 coverage starts) stays in the dataset with an explicit `unmatched_reason`,
  so "no match" is never confused with "no data".

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `07` — Figures

All 6 figures are produced by `python -m person5.run` from `data/final`-equivalent inputs; each
figure's underlying numbers are in `person5/outputs/tables/`. Full write-up: `reports/visualization_notes.md`.

<table>
<tr><td width="50%" valign="top">

**1. Laureates per decade by category**
<br/>`reports/figures/01_laureates_per_decade_category.png`
<br/>The 2000s had the most awards (123); the 1910s the fewest (40). Economic Sciences only starts in 1969.

</td><td width="50%" valign="top">

**2. Age at award by category**
<br/>`reports/figures/02_age_at_award_by_category.png`
<br/>Physics laureates are youngest at award (median 56); Literature laureates oldest (median 67). Range: 17-97.

</td></tr>
<tr><td width="50%" valign="top">

**3. Top 15 countries by laureates per 10M people**
<br/>`reports/figures/03_top15_countries_per10m.png`
<br/>Sweden leads (28.3 per 10M). The US has the most laureates overall (306) but ranks 15th per capita.

</td><td width="50%" valign="top">

**4. Missing-value share, before vs. after cleaning**
<br/>`reports/figures/04_missing_share_before_after.png`
<br/>25 columns have missing values; shares are unchanged by cleaning since nothing was imputed.

</td></tr>
<tr><td width="50%" valign="top">

**5. World Bank population (2025), before vs. after cleaning**
<br/>`reports/figures/05_numeric_before_after_cleaning.png`
<br/>Removing the 49 non-country rows drops the max from "World" (8.22B) to India (1.46B); no real country value changed.

</td><td width="50%" valign="top">

**6. Rows matched vs. found in only one source**
<br/>`reports/figures/06_matched_vs_only_one_source.png`
<br/>697 of 1,036 prizes (67.3%) matched a same-year population; most unmatched rows predate World Bank coverage.

</td></tr>
</table>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `08` — Limitations

- **Population match rate is 67.3%, not 100%**, mainly because World Bank population data only covers
  1960-2025 while Nobel Prizes go back to 1901 — 332 of the 339 unmatched rows are simply outside that
  range, not a data-quality problem.
- **Wikipedia's country counts will not exactly match the Nobel API's**, by design: Wikipedia attributes
  laureates by current multi-country/residence convention, while this project's primary dataset uses
  birth/founding country. The two are compared, never silently reconciled into one number.
- **A handful of country mappings still need human judgment:** Palestine, Tibet and one ambiguous
  historical-state split (no single current successor) are flagged in
  `person4/fuzzy_match_review.csv` / `person4/team_review_cases.csv` rather than auto-resolved.
- **No gender, geographic or institutional bias correction.** Historical under-representation (e.g. of
  women, or of countries outside Europe/North America in early decades) is a property of who was actually
  awarded Nobel Prizes, and this project reports it as-is rather than adjusting for it.
- **Ages are approximate for 26 laureates** (2.5%) whose birth date is known only to the year, flagged via
  `age_status = approximate` rather than presented as exact.

### Personal twist

Per the course's anti-copy rule, this team's unique parameter is the **2000-2025 award-year window**,
set in `config.yaml` -> `team_date_range`. It does not filter the published dataset (`data/final/nobel_final.csv`
still carries the full 1901-2025 history, since several defense questions need it) — `python -m src.personal_twist`
generates a dedicated `reports/personal_twist_report.md` focused on that window (320 of 1,036 rows, 30.9%).

### Bonus: schema validation with Pandera

On top of the 12 required validation checks in `src/validation.py`, `src/schema_check.py` declares the same
kind of rules (valid award years, unique IDs, known categories, legal prize shares) as a reusable
[Pandera](https://pandera.readthedocs.io/) schema instead of hand-written `if` statements, and runs as the
pipeline's last stage. Run it alone with `python -m src.schema_check`.

### Bonus: read-only fullstack viewer (Flask + vanilla JS)

`webapp/` is a small, read-only fullstack app over the pipeline's own outputs — a Flask API
(`webapp/backend/app.py`) serving `data/final/nobel_final.csv`, `reports/figures/` and `reports/*.md`,
and a custom HTML/CSS/JS frontend (`webapp/frontend/`). It never recomputes anything. Run the pipeline
first, then:
```
python -m webapp.backend.app
```
and open `http://localhost:5000`. It has 4 views: **Year Spotlight** (pick a year, see every laureate
that year grouped by category, with a different visual "vibe" per decade, 1900s–2020s, and a link to
each laureate's official nobelprize.org profile, built from `laureate_id`), **Data Explorer** (search
and filter the full table), **Figures** (the 6 required figures), and **Reports** (validation,
personal-twist and integration reports). This project's 3 declared sources (Nobel API, Wikipedia,
World Bank) don't include photos or the laureate's actual published paper, so the app links out to the
laureate's real official page instead of fabricating either.

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `09` — The Team

<div align="center">

| | Member | Focus | Key files |
|:-:|:--|:--|:--|
| `01` | **Aya** | Wikipedia Scraping & Text Processing | `src/wikipedia_scraper.py`, `src/text_processing.py` |
| `02` | **Omnya** | Nobel API & Data Integration | `src/api_fetch.py`, `src/nobel_api_transform.py`, `src/integration.py` |
| `03` | **Yasmin** | Data Discovery & Profiling | `src/role1.py`, `src/profiling.py`, `src/raw_snapshots.py` |
| `04` | **Malak Adel** | Data Cleaning & Country Mapping | `person4/cleaning.py`, `person4/fuzzy_matching.py` |
| `05` | **Rahma** | Dates, Reshaping & Visualization | `person5/run.py`, `person5/figures.py`, `person5/transformations.py` |
| `06` | **Alaa** | Validation & Publishing | `src/validation.py`, `src/publish.py`, `src/pipeline.py` |

</div>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `10` — Project Structure

```text
NobelScope/
│
├── config.yaml          # paths, source URLs, network/retry settings
├── schedule.md           # when the pipeline runs and the retry plan
├── requirements.txt
│
├── data/
│   ├── raw/              # Original source snapshots + MANIFEST.csv (SHA-256 verified)
│   ├── interim/          # Intermediate per-stage outputs
│   ├── rejected/         # Rows excluded during cleaning, with the reason
│   └── final/            # nobel_final.csv + data_dictionary.csv (the published dataset)
│
├── src/                  # Person 1/2/3/6 modules + the pipeline entry point
│   ├── api_fetch.py
│   ├── nobel_api_transform.py
│   ├── integration.py
│   ├── validation.py
│   ├── publish.py
│   └── pipeline.py
│
├── person4/               # Person 4: cleaning & country mapping
├── person5/               # Person 5: dates, reshaping, figures
│
├── tests/
├── reports/                # Generated reports + reports/figures/
├── logs/                   # logs/pipeline.log (shared, UTC)
└── README.md
```

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:E3C16F,45:1C3F73,100:0A1A33&height=170&section=footer&text=NobelScope&fontSize=34&fontColor=FBF7EE&fontAlignY=68&animation=fadeIn" width="100%"/>

<sub>🏅 Turning historical data into discovery.</sub>

</div>
