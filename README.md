# 🏆 NobelScope

```html
<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0B132B,45:1C2541,75:1E3A8A,100:C9A227&height=250&section=header&text=NobelScope&fontSize=75&fontColor=FFFFFF&fontAlignY=38&animation=fadeIn&desc=Nobel%20Prize%20Data%20Wrangling%20%7C%20Research%20%26%20Analytics&descSize=18&descAlignY=60" width="100%"/>

</div>
```

### Nobel Prizes & Laureates — Data Wrangling Project

**Turning raw data into structured data and meaningful insights.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.2.3-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Nobel API](https://img.shields.io/badge/Nobel_API-v2.1-D4AF37?style=for-the-badge)
![Tests](https://img.shields.io/badge/Tests-13%2F13_Passing-22C55E?style=for-the-badge)
![Integrity](https://img.shields.io/badge/SHA256-17%2F17_Verified-0EA5E9?style=for-the-badge)

</div>

---

## ✨ About NobelScope

NobelScope is a collaborative Data Wrangling project that explores Nobel Prize laureates, award categories, countries, population, gender, and historical trends.

The project combines multiple data sources and builds a reproducible pipeline for:

> **Collect → Profile → Extract → Clean → Transform → Integrate → Validate → Analyze**

---

## 🎯 Research Questions

- How have Nobel Prizes changed across decades and categories?
- Which countries have the highest laureate counts?
- How do laureate counts compare relative to population?
- How do age and gender distributions vary across categories?
- How do Nobel country statistics compare with Wikipedia?
- What data-quality issues appear when integrating different sources?

---

## 🌐 Data Sources

| Source | Coverage | Format |
|---|---|---|
| 🏆 Nobel Prize API v2.1 | 1,028 laureates · 1,036 prize records | JSON |
| 🌍 World Bank Population | 266 economies/aggregates · 1960–2025 | CSV |
| 📝 Wikipedia | 83 country rows | HTML |

### Source Links

- [Nobel Prize API](https://api.nobelprize.org/2.1/laureates)
- [World Bank Population — SP.POP.TOTL](https://data.worldbank.org/indicator/SP.POP.TOTL)
- [Wikipedia — Nobel Laureates by Country](https://en.wikipedia.org/wiki/List_of_Nobel_laureates_by_country)

---

## ⚡ Project Pipeline

<div align="center">

<img src="https://img.shields.io/badge/01-Discovery_%26_Profiling-22C55E?style=for-the-badge"/>
<img src="https://img.shields.io/badge/02-API_%26_Integration-22C55E?style=for-the-badge"/>
<img src="https://img.shields.io/badge/03-Scraping_%26_Text-FACC15?style=for-the-badge"/>
<img src="https://img.shields.io/badge/04-Cleaning-38BDF8?style=for-the-badge"/>
<img src="https://img.shields.io/badge/05-Transformation-8B5CF6?style=for-the-badge"/>
<img src="https://img.shields.io/badge/06-Validation-EC4899?style=for-the-badge"/>

</div>

```mermaid
flowchart TD
    A["📦 Raw Data Sources"] --> B["🔎 Discovery & Profiling"]
    B --> C["🌐 Nobel API & Integration"]
    C --> D["🕷️ Scraping & Text Processing"]
    D --> E["🧹 Cleaning & Country Mapping"]
    E --> F["🔄 Dates & Transformations"]
    F --> G["📊 Visualization"]
    G --> H["✅ Validation & Final Dataset"]

    style A fill:#172554,color:#ffffff
    style B fill:#16A34A,color:#ffffff
    style C fill:#16A34A,color:#ffffff
    style D fill:#D4AF37,color:#111111
    style E fill:#0284C7,color:#ffffff
    style F fill:#7C3AED,color:#ffffff
    style G fill:#DB2777,color:#ffffff
    style H fill:#172554,color:#ffffff
```

---

## 👥 Meet Our Team

<div align="center">

### Six Members · Six Responsibilities · One Pipeline

</div>

<table>
<tr>
<td width="50%" align="center">

### 🟢 Yasmin

**Source Discovery & Data Profiling**

- Source evaluation
- Raw data collection
- Snapshot management
- SHA-256 manifest
- File readers
- Initial profiling
- Data quality report

**STATUS: COMPLETED**

</td>
<td width="50%" align="center">

### 🟢 Omnya

**Nobel API & Data Integration**

- API extraction & pagination
- JSON transformation
- Laureate-prize dataset
- World Bank integration
- Wikipedia comparison
- Unit & integration tests

**STATUS: COMPLETED**

</td>
</tr>

<tr>
<td width="50%" align="center">

### 🟡 Aya

**Wikipedia Scraping & Text Processing**

- Wikipedia scraping
- `robots.txt` compliance
- HTML caching
- Motivation text processing
- Regex feature extraction

**STATUS: NEXT**

</td>
<td width="50%" align="center">

### 🔵 Malak Adel

**Data Cleaning & Country Mapping**

- Missing-value handling
- Deduplication
- Fuzzy matching
- Historical country mapping
- Rejected records
- Change log

**STATUS: PENDING**

</td>
</tr>

<tr>
<td width="50%" align="center">

### 🔵 Rahma

**Transformation & Visualization**

- Date parsing
- Partial birth-date handling
- Age-at-award calculations
- Population reshaping
- Aggregation
- Six visualizations

**STATUS: PENDING**

</td>
<td width="50%" align="center">

### 🔵 Malak

**Validation & Final Publishing**

- Data validation
- Centralized logging
- Pipeline orchestration
- Configuration
- Final dataset
- Data dictionary & reports

**STATUS: PENDING**

</td>
</tr>
</table>

---

## 💎 Omnya's Contribution — Person 2

<div align="center">

![Role](https://img.shields.io/badge/ROLE-API_&_INTEGRATION-2563EB?style=for-the-badge)
![Status](https://img.shields.io/badge/STATUS-COMPLETED-16A34A?style=for-the-badge)
![Tests](https://img.shields.io/badge/TESTS-13_PASSED-22C55E?style=for-the-badge)

</div>

### Responsibilities

- Developed the Nobel API v2.1 extraction workflow.
- Implemented pagination, retries, offline and live modes.
- Transformed nested JSON into laureate-prize records.
- Integrated Nobel data with World Bank population.
- Compared Nobel country counts with Wikipedia.
- Preserved unmatched records with documented reasons.
- Implemented unit and integration tests.

### Deliverables

| File | Description |
|---|---|
| `src/api_fetch.py` | API extraction, pagination, retries and modes |
| `src/nobel_api_transform.py` | Nobel JSON transformation |
| `src/integration.py` | Population integration and country comparison |
| `tests/test_person2_api_and_integration.py` | Person 2 tests |
| `nobel_api_extracted.csv` | Extracted laureate-prize dataset |
| `integrated_dataset.csv` | Integrated dataset |
| `country_comparison.csv` | Country comparison |
| `merge_unmatched_records.csv` | Unmatched records |
| `api_extraction_report.md` | API extraction documentation |
| `integration_report.md` | Integration report |

---

## 📊 Dataset Overview

| Dataset | Grain | Rows |
|---|---|---:|
| Raw Nobel API | Laureate | 1,028 |
| Extracted Nobel | Laureate-Prize | 1,036 |
| World Bank Raw | Economy/Aggregate | 266 |
| World Bank Long | Economy-Year | 14,322 |
| Wikipedia Raw | Country | 83 |
| Integrated Dataset | Laureate-Prize | 1,036 |
| Unmatched Log | Nobel Records | 655 |
| Country Comparison | Country | 97 |

### Integration Results

<div align="center">

![Matched](https://img.shields.io/badge/Population_Matched-381-16A34A?style=for-the-badge)
![Unmatched](https://img.shields.io/badge/Unmatched_Retained-655-F59E0B?style=for-the-badge)
![Total](https://img.shields.io/badge/Total-1036-2563EB?style=for-the-badge)

</div>

| Comparison Result | Count |
|---|---:|
| Exact matches | 42 |
| Mismatches | 30 |
| Nobel-only countries | 14 |
| Wikipedia-only countries | 11 |

> All unmatched records are retained. No silent record dropping is performed.

---

## 🧠 Data Wrangling Decisions

<details>
<summary><b>1. Raw Data Integrity</b></summary>

Raw files are immutable and verified using SHA-256 hashes.

**17/17 files verified.**

Implementation: `src/raw_snapshots.py`

</details>

<details>
<summary><b>2. World Bank CSV Handling</b></summary>

The four metadata rows are skipped before reading the CSV.

```python
pd.read_csv(file_path, skiprows=4)
```

</details>

<details>
<summary><b>3. Laureate-Prize Transformation</b></summary>

Nested `nobelPrizes[]` records are unpacked into separate prize rows.

```text
1,028 laureates → 1,036 prize records
```

Composite identifier:

```text
laureate_prize_id = laureate_id + "_" + prize_id
```

</details>

<details>
<summary><b>4. Individuals & Organizations</b></summary>

- 1,000 individuals
- 28 organizations
- 31 organization prize records

Organization structures and founding-country fields are handled separately.

</details>

<details>
<summary><b>5. Time-Aligned Integration</b></summary>

Population data is joined using:

```text
(standardized_country, award_year)
```

A left join with many-to-one validation prevents unintended row duplication.

</details>

<details>
<summary><b>6. Unmatched Records</b></summary>

Unmatched records remain in the dataset with explicit merge-status and reason columns.

</details>

<details>
<summary><b>7. Country Mapping</b></summary>

Country-name differences are documented transparently. Historical mapping will be incorporated after the reviewed mapping file is supplied.

</details>

---

## 📈 Planned Visualizations

| Figure | Analysis | Visualization |
|---|---|---|
| 01 | Laureates per decade by category | Grouped bar |
| 02 | Age at award by category | Box plot |
| 03 | Top 15 countries per 10M people | Horizontal bar |
| 04 | Missing values before vs. after | Horizontal bar |
| 05 | Numeric distribution before vs. after cleaning | Histogram / box plot |
| 06 | Matched vs. single-source records | Bar chart |

---

## 🚀 How to Run

### 1. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 2. Verify Raw Data

```powershell
python -m src.role1 verify
```

### 3. Run Baseline Profiling

```powershell
python -m src.pipeline
```

### 4. Run Nobel API Extraction

```powershell
python -m src.api_fetch --offline
```

### 5. Transform Nobel Records

```powershell
python -m src.nobel_api_transform
```

### 6. Run Integration

```powershell
python -m src.integration
```

### 7. Run Tests

```powershell
python -m pytest -v
```

### Optional — Live API Mode

```powershell
python -m src.api_fetch --live
python -m src.api_fetch --sample
```

---

## ⚠️ Known Limitations

- Nobel and World Bank temporal coverage differ.
- Historical country names require reviewed mapping.
- Nobel and Wikipedia use different country attribution rules.
- Some organizations have incomplete country information.
- Partial birth dates limit exact age calculations.
- Final team date-range configuration is pending.

---

## 📁 Repository Structure

```text
NobelScope/
├── data/
│   ├── raw/
│   │   ├── MANIFEST.csv
│   │   ├── nobel/
│   │   ├── world_bank/
│   │   └── wikipedia/
│   ├── interim/
│   ├── rejected/
│   └── final/
├── src/
│   ├── api_fetch.py
│   ├── nobel_api_transform.py
│   ├── integration.py
│   ├── raw_snapshots.py
│   └── ...
├── tests/
├── reports/
│   ├── figures/
│   ├── source_evaluation.md
│   ├── data_quality_report.md
│   ├── api_extraction_report.md
│   └── integration_report.md
├── requirements.txt
└── README.md
```

---

## 📑 Project Reports

- `reports/source_evaluation.md`
- `reports/data_quality_report.md`
- `reports/api_extraction_report.md`
- `reports/integration_report.md`
- `reports/figures/`

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:D4AF37,50:1D4ED8,100:0B1020&height=100&section=footer&animation=fadeIn" width="100%" alt="Blue and gold footer"/>

### NobelScope

**Project 4 · Data Wrangling**

*Six teammates. Multiple sources. One reproducible pipeline.*

</div>
