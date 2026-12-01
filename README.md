
<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:080B16,35:111827,70:312E81,100:0891B2&height=280&section=header&text=NobelScope&fontSize=85&fontColor=FFFFFF&fontAlignY=40&animation=twinkling&desc=DATA%20WRANGLING%20%7C%20NOBEL%20PRIZE%20ANALYTICS&descSize=17&descAlignY=63" width="100%"/>

<br/>

<a href="#"><img src="https://img.shields.io/badge/PYTHON-3776AB?style=flat-square&logo=python&logoColor=white"/></a>
<a href="#"><img src="https://img.shields.io/badge/DATA_WRANGLING-6366F1?style=flat-square"/></a>
<a href="#"><img src="https://img.shields.io/badge/API_INTEGRATION-0891B2?style=flat-square"/></a>
<a href="#"><img src="https://img.shields.io/badge/TEAM_PROJECT-8B5CF6?style=flat-square"/></a>

<br/><br/>

**A data engineering journey through more than a century of Nobel Prize history.**

*Collect · Clean · Integrate · Explore*

</div>

---

## `01` — Overview

NobelScope is a collaborative **Data Wrangling project** exploring Nobel Prize laureates and awards from **1901–2026**.

We combine data from multiple sources, transform raw records into structured datasets, resolve inconsistencies, and prepare reliable data for analysis.

Our focus is not simply collecting data — it's making data usable, traceable, and meaningful.

---

## `02` — Research Focus

<table>
<tr>
<td width="50%">

**🌍 Country Analysis**

Which countries have the greatest Nobel representation?

</td>
<td width="50%">

**📚 Categories**

How are awards distributed across prize categories?

</td>
</tr>
<tr>
<td width="50%">

**👩 Gender Representation**

How has representation changed throughout history?

</td>
<td width="50%">

**🕰️ Age & Trends**

How do laureate ages and award trends change over time?

</td>
</tr>
</table>

---

## `03` — Data Sources

<div align="center">

| Source | Role |
|:---|:---|
| 🏆 Nobel Prize API | Official laureates and prize records |
| 🌐 Wikipedia | Country-level Nobel attribution |
| 📊 World Bank | Population indicators |

</div>

---

## `04` — Pipeline Architecture

<div align="center">

<img src="https://img.shields.io/badge/01-Discovery-111827?style=for-the-badge"/>
<img src="https://img.shields.io/badge/02-Extraction-312E81?style=for-the-badge"/>
<img src="https://img.shields.io/badge/03-Transformation-4338CA?style=for-the-badge"/>

<br/>

<img src="https://img.shields.io/badge/04-Cleaning-4F46E5?style=for-the-badge"/>
<img src="https://img.shields.io/badge/05-Integration-0891B2?style=for-the-badge"/>
<img src="https://img.shields.io/badge/06-Validation-0E7490?style=for-the-badge"/>

</div>

```mermaid
flowchart LR
    A[Data Discovery] --> B[Nobel API]
    A --> C[World Bank]
    A --> D[Wikipedia]

    B --> E[Extraction & Transformation]
    C --> F[Cleaning & Standardization]
    D --> F

    E --> G[Integration]
    F --> G

    G --> H[Validation]
    H --> I[Analysis & Visualization]
```

---

## `05` — The Team

<div align="center">

| | Member | Focus |
|:--:|:--|:--|
| `01` | **Yasmin** | Data Discovery & Profiling |
| `02` | **Omnya Ayman** | Nobel API & Data Integration |
| `03` | **Aya** | Wikipedia Scraping & Text Processing |
| `04` | **Malak Adel** | Data Cleaning & Country Mapping |
| `05` | **Rahma** | Date Processing, Reshaping & Visualization |
| `06` | **Malak** | Validation & Publishing |

</div>

---

## `06` — Data Snapshot

<div align="center">

| Dataset | Records |
|:--|--:|
| Nobel API — Raw | 1,028 |
| Nobel — Prize Level | 1,036 |
| World Bank — Raw | 266 |
| World Bank — Long Format | 14,322 |
| Wikipedia Countries | 83 |
| **Integrated Dataset** | **1,036** |

</div>

### Integration Highlights

- **381** records matched with population data.
- **655** unmatched records retained.
- **36.78%** population matching rate.
- **97** countries included in attribution comparison.
- **42** exact matches between sources.
- **30** country attribution mismatches.

---

## `07` — Data Quality

We prioritize transparency and reproducibility throughout the pipeline.

| Challenge | Approach |
|:--|:--|
| Missing values | Analyze and document |
| Country inconsistencies | Standardize country names |
| Historical country differences | Preserve and flag |
| Unmatched records | Retain instead of silently dropping |
| Nested API structures | Transform into structured tables |
| Multiple prizes | Expand into prize-level records |
| Raw source integrity | Preserve original snapshots |

<details>
<summary><b>🔎 Integration methodology</b></summary>

<br/>

- Integration key: standardized country + award year.
- Left join used to preserve Nobel records.
- Join validation applied to population data.
- Unmatched records documented for further review.
- Raw source files maintained independently.
- SHA-256 checksums used for file integrity verification.

</details>

---

## `08` — Visualization Roadmap

Our planned analytical outputs include:

- Nobel awards by decade and category.
- Age at award across different categories.
- Top countries relative to population.
- Missingness before and after cleaning.
- Numerical distributions before and after preprocessing.
- Source matching and unmatched record analysis.

---

## `09` — Project Structure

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
├── reports/
├── notebooks/
├── requirements.txt
└── README.md
```

---

## `10` — Getting Started

```bash
git clone <repository-url>
cd NobelScope
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the pipeline:

```bash
python -m src.pipeline
```

Run API extraction in offline mode:

```bash
python -m src.api_fetch --offline
```

Run transformation and integration:

```bash
python -m src.nobel_api_transform
python -m src.integration
```

Run tests:

```bash
python -m pytest -v
```

---

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0891B2,50:312E81,100:080B16&height=140&section=footer" width="100%"/>

**NobelScope**

<sub>Turning historical data into discovery.</sub>

</div>
```
