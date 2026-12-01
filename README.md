```markdown
<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0B132B,45:1C2541,75:1E3A8A,100:C9A227&height=260&section=header&text=NobelScope&fontSize=75&fontColor=FFFFFF&fontAlignY=38&animation=fadeIn&desc=Nobel%20Prize%20Data%20Wrangling%20%7C%20Research%20%26%20Analytics&descSize=18&descAlignY=60" width="100%"/>

<br>

<img src="https://img.shields.io/badge/Project-Data%20Wrangling-1C2541?style=for-the-badge"/>
<img src="https://img.shields.io/badge/Python-Data%20Pipeline-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
<img src="https://img.shields.io/badge/API-Nobel%20Prize-0B132B?style=for-the-badge"/>
<img src="https://img.shields.io/badge/Team-6%20Members-C9A227?style=for-the-badge"/>

### Turning Nobel Prize Data into Meaningful Insights

</div>

---

## 📌 About the Project

**NobelScope** is a data wrangling and integration project that explores Nobel Prize laureates and awards from **1901 to 2026**.

The project combines data from multiple sources, handles inconsistencies, standardizes country information, processes missing values, and prepares an integrated dataset for analysis and visualization.

Our goal is to investigate how Nobel awards vary across countries, categories, genders, ages, and historical periods.

---

## 🎯 Research Questions

- Which countries have the highest number of Nobel laureates?
- How does the distribution of Nobel Prizes change across categories?
- How has female representation evolved over time?
- What is the relationship between laureate age and Nobel Prize category?
- Which countries have the highest Nobel laureate counts relative to population?
- How do Nobel API country attribution and Wikipedia attribution differ?

---

## 🌐 Data Sources

| Source | Description | Data |
|---|---|---|
| Nobel Prize API | Official Nobel laureates and prize records | Laureates, prizes, categories, dates, countries |
| World Bank | Population indicators | Population by country and year |
| Wikipedia | Nobel Prize country attribution | Country-level laureate counts |

---

## ⚙️ Data Pipeline

<div align="center">

```mermaid
flowchart TD
    A["🔍 Discovery & Profiling"] --> B["🏆 Nobel API Extraction"]
    B --> C["🔄 API Transformation"]
    C --> D["🌐 Wikipedia Scraping"]
    D --> E["🧹 Cleaning & Country Mapping"]
    E --> F["🔗 Data Integration"]
    F --> G["📊 Validation & Analysis"]
    G --> H["📈 Visualizations"]

    style A fill:#0B132B,color:#fff
    style B fill:#1C2541,color:#fff
    style C fill:#1E3A8A,color:#fff
    style D fill:#1E3A8A,color:#fff
    style E fill:#334155,color:#fff
    style F fill:#334155,color:#fff
    style G fill:#C9A227,color:#111
    style H fill:#C9A227,color:#111
```

</div>

### Pipeline Stages

| Stage | Description |
|---|---|
| 01 — Discovery & Profiling | Inspect sources, understand schemas, and identify data quality issues |
| 02 — Nobel API & Integration | Extract Nobel data, transform nested records, and integrate sources |
| 03 — Wikipedia Scraping | Scrape country attribution data and process text |
| 04 — Cleaning & Country Mapping | Handle inconsistencies and standardize country names |
| 05 — Dates, Reshaping & Visualization | Process dates, reshape data, and create visualizations |
| 06 — Validation & Publishing | Validate outputs, document results, and prepare final deliverables |

---

## 👥 Meet Our Team

<div align="center">

| Team Member | Responsibility | Main Deliverables |
|:---:|---|---|
| **Yasmin** | 🔍 Discovery & Profiling | Source investigation, data profiling, schema analysis |
| **Omnya Ayman** | 🏆 Nobel API & Integration | API extraction, transformation, source integration |
| **Aya** | 🌐 Wikipedia Scraping & Text | Web scraping, text processing, attribution extraction |
| **Malak Adel** | 🧹 Cleaning & Country Mapping | Data cleaning, country standardization, mapping |
| **Rahma** | 📊 Dates, Reshaping & Figures | Date processing, reshaping, visualizations |
| **Malak** | ✅ Validation & Publishing | Validation, quality checks, final documentation |

</div>

---

## 🏆 Nobel Prize API & Integration

### Contribution — Omnya Ayman

The API and integration stage focuses on retrieving Nobel Prize data, transforming nested JSON structures, and combining the Nobel dataset with population and Wikipedia information.

#### Main Tasks

- Fetch Nobel Prize data through the official API.
- Handle pagination, retries, and API requests.
- Transform nested API responses into structured tabular data.
- Convert laureate-level data into laureate–prize records.
- Integrate Nobel data with World Bank population data.
- Compare Nobel and Wikipedia country attribution.
- Preserve unmatched records rather than silently dropping data.
- Implement tests for extraction, transformation, and integration.

#### Deliverables

| File | Description |
|---|---|
| `src/api_fetch.py` | Nobel API extraction |
| `src/nobel_api_transform.py` | API transformation |
| `src/integration.py` | Data integration logic |
| `tests/test_person2_api_and_integration.py` | Integration and API tests |
| `data/interim/nobel_api_extracted.csv` | Extracted Nobel data |
| `data/processed/integrated_dataset.csv` | Integrated dataset |
| `data/processed/country_comparison.csv` | Country attribution comparison |
| `data/processed/merge_unmatched_records.csv` | Unmatched integration records |
| `reports/api_extraction_report.md` | API extraction report |
| `reports/integration_report.md` | Integration report |

---

## 📊 Dataset Overview

| Dataset | Rows | Columns |
|---|---:|---:|
| Nobel API Raw | 1,028 | 110 |
| Nobel Extracted | 1,036 | 45 |
| World Bank Raw | 266 | 71 |
| World Bank Long | 14,322 | 4 |
| Wikipedia Countries | 83 | 2 |
| Integrated Dataset | 1,036 | 53 |

### Integration Results

- **1,036** Nobel prize-level records
- **381** records matched with population data
- **655** unmatched records retained
- **36.78%** population match rate
- **97** country comparison records
- **42** exact country matches
- **30** country mismatches
- **14** Nobel-only countries
- **11** Wikipedia-only countries

---

## 🧹 Data Quality & Decisions

| Issue | Handling Strategy |
|---|---|
| Nested API responses | Transformed into structured records |
| Multiple prizes per laureate | Expanded into prize-level records |
| Inconsistent country names | Standardized through country mapping |
| Missing population values | Preserved and documented |
| Unmatched countries | Retained and flagged |
| Historical country differences | Documented for review |
| Partial birth dates | Preserved with available precision |
| Missing values | Investigated and documented |
| Duplicate records | Checked during validation |
| Raw source files | Preserved as immutable snapshots |

### Data Integrity

Raw source snapshots were preserved to maintain reproducibility.

- SHA-256 checksums were generated.
- Raw files were not modified during processing.
- Source data and transformed datasets were kept separately.
- Integration was performed using standardized country and award year.
- Unmatched records were retained for further investigation.

---

## 📈 Planned Visualizations

The final analysis aims to include:

1. Nobel laureates by decade and category.
2. Age at award across Nobel categories.
3. Top countries by Nobel laureates per 10 million people.
4. Missing values before and after cleaning.
5. Numeric distributions before and after preprocessing.
6. Comparison of matched and unmatched source records.

---

## 🧪 Testing

The project includes automated tests covering API extraction, transformation, and integration.

```bash
python -m pytest -v
```

The API and integration component currently includes **13 tests**.

---

## 🚀 How to Run

### 1. Clone the Repository

```bash
git clone <repository-url>
cd NobelScope
```

### 2. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Verify Raw Data

```bash
python -m src.role1 verify
```

### 4. Run the Pipeline

```bash
python -m src.pipeline
```

### 5. Run API Extraction in Offline Mode

```bash
python -m src.api_fetch --offline
```

### 6. Transform Nobel API Data

```bash
python -m src.nobel_api_transform
```

### 7. Run Integration

```bash
python -m src.integration
```

### 8. Run Tests

```bash
python -m pytest -v
```

---

## 📁 Project Structure

```text
NobelScope/
│
├── data/
│   ├── raw/
│   ├── interim/
│   └── processed/
│
├── src/
│   ├── api_fetch.py
│   ├── nobel_api_transform.py
│   ├── integration.py
│   └── pipeline.py
│
├── tests/
│
├── reports/
│
├── notebooks/
│
├── requirements.txt
│
└── README.md
```

---

## 📑 Reports

Project reports document:

- Data source investigation
- API extraction
- Data transformation
- Integration process
- Country comparison
- Data quality issues
- Validation results
- Research findings

---

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:C9A227,50:1E3A8A,100:0B132B&height=120&section=footer" width="100%"/>

### NobelScope
**Data • Discovery • Insight**

*Exploring Nobel Prize history through data.*

</div>
```
