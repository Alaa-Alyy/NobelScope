# 🏆 NobelScope

\<div align="center">

\<!-- Animated Gradient Header -->

\<img src="[https://capsule-render.vercel.app/api?type=waving&color=0:020617,20:0F172A,45:1D4ED8,75\:D4AF37,100:020617&height=240&section=header&text=NobelScope&fontSize=72&fontColor=FFFFFF&fontAlignY=38&animation=twinkling&desc=Nobel%20Prizes%20%7C%20Laureates%20%7C%20Data%20Wrangling&descSize=20&descAlignY=62](https://capsule-render.vercel.app/api?type=waving\&color=0:020617,20:0F172A,45:1D4ED8,75\:D4AF37,100:020617\&height=240\&section=header\&text=NobelScope\&fontSize=72\&fontColor=FFFFFF\&fontAlignY=38\&animation=twinkling\&desc=Nobel%20Prizes%20%7C%20Laureates%20%7C%20Data%20Wrangling\&descSize=20\&descAlignY=62)" width="100%"/>

\<h3>✨ From Raw Data to Meaningful Insights ✨\</h3>

\<p>
An end-to-end data wrangling project exploring Nobel Prize laureates,
countries, awards, population, and historical patterns.
\</p>

\<img src="[https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=17&duration=3500&pause=1000&color=D4AF37&center=true&vCenter=true&width=700&lines=Explore+%7C+Extract+%7C+Clean+%7C+Transform+%7C+Integrate+%7C+Analyze;Building+a+Reproducible+Data+Pipeline;Nobel+Prize+Data+%2B+World+Bank+%2B+Wikipedia](https://readme-typing-svg.demolab.com?font=Fira+Code\&weight=600\&size=17\&duration=3500\&pause=1000\&color=D4AF37\&center=true\&vCenter=true\&width=700\&lines=Explore+%7C+Extract+%7C+Clean+%7C+Transform+%7C+Integrate+%7C+Analyze;Building+a+Reproducible+Data+Pipeline;Nobel+Prize+Data+%2B+World+Bank+%2B+Wikipedia)" />

\<br/>





\


\</div>

---

\<div align="center">

### 🌟 About The Project

\</div>

**NobelScope** is a collaborative Data Wrangling project that brings Nobel Prize data together with population statistics and country-level information to discover meaningful patterns and insights.

The project builds a reproducible pipeline that collects, profiles, cleans, transforms, integrates, validates, and analyzes data from multiple sources.

\<details>
\<summary>🔍 \<b>Research Questions\</b>\</summary>

- How have Nobel Prizes changed across decades and categories?
- Which countries have the highest numbers of Nobel laureates?
- How does laureate distribution relate to population size?
- How do gender and age at award vary across Nobel categories?
- How consistent are Nobel country statistics with Wikipedia?
- What data quality issues appear when combining different sources?

\</details>

---

\<div align="center">

## ⚡ Pipeline Overview

\<img src="[https://img.shields.io/badge/01-Discovery\_%26_Profiling-22C55E?style=for-the-badge](https://img.shields.io/badge/01-Discovery_%26_Profiling-22C55E?style=for-the-badge)"/> \<img src="[https://img.shields.io/badge/02-API\_%26_Integration-22C55E?style=for-the-badge](https://img.shields.io/badge/02-API_%26_Integration-22C55E?style=for-the-badge)"/> \<img src="[https://img.shields.io/badge/03-Scraping\_%26_Text-FACC15?style=for-the-badge](https://img.shields.io/badge/03-Scraping_%26_Text-FACC15?style=for-the-badge)"/> \<img src="[https://img.shields.io/badge/04-Cleaning-38BDF8?style=for-the-badge](https://img.shields.io/badge/04-Cleaning-38BDF8?style=for-the-badge)"/> \<img src="[https://img.shields.io/badge/05-Transformation-38BDF8?style=for-the-badge](https://img.shields.io/badge/05-Transformation-38BDF8?style=for-the-badge)"/> \<img src="[https://img.shields.io/badge/06-Validation-38BDF8?style=for-the-badge](https://img.shields.io/badge/06-Validation-38BDF8?style=for-the-badge)"/>

\</div>

```mermaid
flowchart TD
    A["📦 Raw Sources"] --> B["🔎 Discovery & Profiling"]
    B --> C["🌐 API Extraction & Integration"]
    C --> D["🕷️ Wikipedia Scraping & Text"]
    D --> E["🧹 Cleaning & Country Mapping"]
    E --> F["🔄 Dates & Transformations"]
    F --> G["📊 Visualization"]
    G --> H["✅ Validation & Final Dataset"]

    style A fill:#0F172A,color:#fff
    style B fill:#16A34A,color:#fff
    style C fill:#16A34A,color:#fff
    style D fill:#D4AF37,color:#111
    style E fill:#0284C7,color:#fff
    style F fill:#0284C7,color:#fff
    style G fill:#7C3AED,color:#fff
    style H fill:#0F172A,color:#fff
```

---

## 🌐 Data Sources

\<div align="center">

|         📚 Source        |              📊 Coverage              |  ⚙️ Format  |
| :----------------------: | :-----------------------------------: | :---------: |
|  🏆 Nobel Prize API v2.1 | 1,028 laureates · 1,036 prize records | Nested JSON |
| 🌍 World Bank Population |       266 economies · 1960–2025       |     CSV     |
|       📝 Wikipedia       |            83 country rows            |  HTML Table |

\</div>

### 🔗 Sources

- 🏆 [Nobel Prize API v2.1](https://api.nobelprize.org/2.1/laureates)
- 🌍 [World Bank Population — SP.POP.TOTL](https://data.worldbank.org/indicator/SP.POP.TOTL)
- 📝 [Wikipedia — Nobel Laureates by Country](https://en.wikipedia.org/wiki/List_of_Nobel_laureates_by_country)

### ⚠️ Data Quality Challenges

| Source     | Challenges                                                                                 |
| ---------- | ------------------------------------------------------------------------------------------ |
| Nobel API  | Nested structures, multiple prizes, organizations, historical country names, partial dates |
| World Bank | Metadata rows, wide-format years, aggregate regions, unnamed columns                       |
| Wikipedia  | Footnotes, count ranges, parentheses, laureates listed under multiple countries            |

---

## 👩‍💻 Meet The Team

\<div align="center">

### 🚀 Six Members · Six Stages · One Pipeline

\</div>

\<table>
\<tr>
\<td align="center" width="50%">

### 🟢 01 · Yasmin

**Source Discovery & Data Profiling**

🔹 Source evaluation
🔹 Raw data collection & snapshots
🔹 SHA-256 manifest
🔹 File readers
🔹 Initial data profiling
🔹 Data quality report

\<kbd>STATUS: COMPLETED\</kbd>

\</td>

\<td align="center" width="50%">

### 🟢 02 · Omnya

**Nobel API & Data Integration**

🔹 API extraction & pagination
🔹 JSON transformation
🔹 Laureate–Prize dataset
🔹 World Bank integration
🔹 Wikipedia comparison
🔹 Unit & integration testing

\<kbd>STATUS: COMPLETED\</kbd>

\</td>
\</tr>

\<tr>
\<td align="center" width="50%">

### 🟡 03 · Aya

**Web Scraping & Text Processing**

🔹 Wikipedia scraping
🔹 `robots.txt` compliance
🔹 HTML caching
🔹 Motivation text processing
🔹 Regex feature extraction

\<kbd>STATUS: NEXT\</kbd>

\</td>

\<td align="center" width="50%">

### 🔵 04 · Malak Adel

**Data Cleaning & Country Mapping**

🔹 Missing-value handling
🔹 Deduplication
🔹 Fuzzy matching
🔹 Historical country mapping
🔹 Rejected records
🔹 Change log

\<kbd>STATUS: PENDING\</kbd>

\</td> \</tr>

\<tr> \<td align="center" width="50%">

### 🔵 05 · Rahma

**Transformation & Visualization**

🔹 Date parsing
🔹 Partial birth-date handling
🔹 Age-at-award calculations
🔹 Population reshaping
🔹 Aggregation
🔹 Six visualizations

\<kbd>STATUS: PENDING\</kbd>

\</td>

\<td align="center" width="50%">

### 🔵 06 · Malak

**Validation & Final Publishing**

🔹 Data validation
🔹 Centralized logging
🔹 Pipeline orchestration
🔹 Configuration
🔹 Final dataset
🔹 Data dictionary & reports

\<kbd>STATUS: PENDING\</kbd>

\</td> \</tr> \</table>

---

## 💎 Person 2 Spotlight — Omnya

\<div align="center">

\<img src="[https://img.shields.io/badge/OWNER-OMNYA-D4AF37?style=for-the-badge](https://img.shields.io/badge/OWNER-OMNYA-D4AF37?style=for-the-badge)"/> \<img src="[https://img.shields.io/badge/ROLE-API\_%26_INTEGRATION-1D4ED8?style=for-the-badge](https://img.shields.io/badge/ROLE-API_%26_INTEGRATION-1D4ED8?style=for-the-badge)"/> \<img src="[https://img.shields.io/badge/STATUS-COMPLETE-16A34A?style=for-the-badge](https://img.shields.io/badge/STATUS-COMPLETE-16A34A?style=for-the-badge)"/>

\</div>

### ⚙️ Main Responsibilities

- Built Nobel API v2.1 extraction workflow.
- Implemented pagination, retries, offline and live modes.
- Transformed nested API records into a laureate-prize dataset.
- Integrated Nobel records with World Bank population data.
- Compared Nobel country counts with Wikipedia.
- Preserved unmatched records for transparent review.
- Created unit and integration tests.

### 📂 Deliverables

| File                                        | Description                                             |
| ------------------------------------------- | ------------------------------------------------------- |
| `src/api_fetch.py`                          | API extraction, pagination, retries, offline/live modes |
| `src/nobel_api_transform.py`                | Nested JSON transformation                              |
| `src/integration.py`                        | Population integration and country comparison           |
| `tests/test_person2_api_and_integration.py` | Person 2 test suite                                     |
| `nobel_api_extracted.csv`                   | Laureate-prize extracted dataset                        |
| `integrated_dataset.csv`                    | Integrated Nobel dataset                                |
| `country_comparison.csv`                    | Country comparison                                      |
| `merge_unmatched_records.csv`               | Unmatched records and reasons                           |
| `api_extraction_report.md`                  | API documentation                                       |
| `integration_report.md`                     | Integration report                                      |

\<div align="center">

### 🧪 Test Results

\<img src="[https://img.shields.io/badge/PYTEST-13%20PASSED-16A34A?style=for-the-badge&logo=pytest&logoColor=white](https://img.shields.io/badge/PYTEST-13%20PASSED-16A34A?style=for-the-badge\&logo=pytest\&logoColor=white)"/>

\</div>

---

## 📈 Dataset Results

| Dataset            | Grain               |   Rows |
| ------------------ | ------------------- | -----: |
| Nobel Raw API      | Laureate            |  1,028 |
| Nobel Extracted    | Laureate–Prize      |  1,036 |
| World Bank Raw     | Economy / Aggregate |    266 |
| World Bank Long    | Economy–Year        | 14,322 |
| Wikipedia Raw      | Country             |     83 |
| Integrated Dataset | Laureate–Prize      |  1,036 |
| Unmatched Log      | Nobel Record        |    655 |
| Country Comparison | Country             |     97 |

### 🔄 Integration Reconciliation

\<div align="center">


\


\</div>

| Result                      | Count |
| --------------------------- | ----: |
| Exact country-count matches |    42 |
| Country-count mismatches    |    30 |
| Nobel-only countries        |    14 |
| Wikipedia-only countries    |    11 |

> **Important:** Unmatched records are retained in the integrated dataset. No silent record dropping is performed.

---

## 🧠 Key Data Wrangling Decisions

\<details>
\<summary>📌 1 — Raw Data Integrity\</summary>

Raw snapshots are immutable and verified using SHA-256 hashes.

`src/raw_snapshots.py`

**17 / 17 raw files verified.**

\</details>

\<details>
\<summary>📌 2 — World Bank CSV Handling\</summary>

Four metadata rows are skipped before reading the CSV header.

```python
pd.read_csv(file_path, skiprows=4)
```

\</details>

\<details> \<summary>📌 3 — Laureate-Prize Transformation\</summary>

Nested `nobelPrizes[]` records are unpacked into separate rows.

```text
1,028 Laureates → 1,036 Prize Records
```

Each prize row receives a traceable composite ID:

```text
laureate_prize_id = laureate_id + "_" + prize_id
```

\</details>

\<details>
\<summary>📌 4 — Individuals & Organizations\</summary>

Laureates are classified by type.

- 1,000 individuals
- 28 organizations
- 31 organization prize records

Different organization founding-country structures are handled.

\</details>

\<details> \<summary>📌 5 — Population Integration\</summary>

Population data is merged using country and award year.

```text
(standardized_country, award_year)
```

A left join with many-to-one validation helps prevent unintended duplication.

\</details>

\<details> \<summary>📌 6 — No Silent Drops\</summary>

All unmatched records are retained and documented with:

- `population_merge_status`
- `unmatched_reason`

\</details>

\<details> \<summary>📌 7 — Country Mapping\</summary>

Country naming differences are documented transparently.

Historical country mapping will be added after Person 4's reviewed mapping file is available.

\</details>

---

## 📊 Planned Visualizations

\<div align="center">

|  #  | Visualization                     | Purpose                         |
| :-: | --------------------------------- | ------------------------------- |
|  01 | Laureates per Decade & Category   | Explore award trends            |
|  02 | Age at Award by Category          | Compare age distributions       |
|  03 | Top 15 Countries per 10M People   | Population-adjusted comparison  |
|  04 | Missing Values Before & After     | Evaluate cleaning               |
|  05 | Numeric Data Before & After       | Compare distributions           |
|  06 | Matched vs. Single-Source Records | Understand integration coverage |

\</div>

---

## ▶️ How to Run

### 🛠️ Installation

```powershell
python -m pip install -r requirements.txt
```

### 🔐 Verify Raw Files

```powershell
python -m src.role1 verify
```

### 📊 Baseline Profiling

```powershell
python -m src.pipeline
```

### 🌐 Person 2 — API Extraction

```powershell
python -m src.api_fetch --offline
```

### 🔄 Transform Nobel API Data

```powershell
python -m src.nobel_api_transform
```

### 🌍 Integration

```powershell
python -m src.integration
```

### 🧪 Run Tests

```powershell
python -m pytest -v
```

### Optional — Live API Mode

```powershell
python -m src.api_fetch --live
python -m src.api_fetch --sample
```

---

## ⚠️ Limitations

- Nobel and World Bank temporal coverage differ.
- Historical country names require reviewed mapping.
- Nobel and Wikipedia use different country attribution rules.
- Some organizations have incomplete country information.
- Partial birth dates limit age calculations.
- Final team date-range configuration is pending.

---

## 📁 Repository Structure

```text
NobelScope/
│
├── data/
│   ├── raw/
│   │   ├── MANIFEST.csv
│   │   ├── nobel/
│   │   ├── world_bank/
│   │   └── wikipedia/
│   ├── interim/
│   ├── rejected/
│   └── final/
│
├── src/
│   ├── api_fetch.py
│   ├── nobel_api_transform.py
│   ├── integration.py
│   ├── raw_snapshots.py
│   └── ...
│
├── tests/
│
├── reports/
│   ├── figures/
│   ├── source_evaluation.md
│   ├── data_quality_report.md
│   ├── api_extraction_report.md
│   └── integration_report.md
│
├── requirements.txt
└── README.md
```

---

## 📑 Reports

- 📋 `reports/source_evaluation.md`
- 🔎 `reports/data_quality_report.md`
- 🌐 `reports/api_extraction_report.md`
- 🔄 `reports/integration_report.md`
- 📊 `reports/figures/`

---

\<div align="center">

\<!-- Animated Footer -->

\<img src="[https://capsule-render.vercel.app/api?type=waving&color=0:020617,30:1E3A8A,65\:D4AF37,100:020617&height=130&section=footer&animation=twinkling](https://capsule-render.vercel.app/api?type=waving\&color=0:020617,30:1E3A8A,65\:D4AF37,100:020617\&height=130\&section=footer\&animation=twinkling)" width="100%"/>

### ✨ NobelScope ✨

**Project 4 · Data Wrangling**

\<sub>Six teammates · Multiple data sources · One reproducible pipeline\</sub>

\<br/>


\


\</div>
