<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0A1A33,35:14305A,70:1C3F73,100:E3C16F&height=330&section=header&text=NobelScope&fontSize=92&fontColor=FBF7EE&fontAlignY=42&animation=fadeIn&desc=DATA%20WRANGLING%20%E2%80%A2%20NOBEL%20PRIZE%20ANALYTICS&descSize=17&descAlignY=66&descColor=E3C16F" width="100%"/>

<br/>

<img src="https://img.shields.io/badge/PYTHON-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
<img src="https://img.shields.io/badge/DATA%20WRANGLING-1C3F73?style=for-the-badge"/>
<img src="https://img.shields.io/badge/API%20INTEGRATION-B8902F?style=for-the-badge"/>
<img src="https://img.shields.io/badge/TEAM%20PROJECT-7A1F2B?style=for-the-badge"/>

<br/><br/>

<a href="#-01--overview"><img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&duration=3200&pause=900&color=F1D98B&center=true&vCenter=true&width=760&height=60&lines=From+1901+to+2026;Collect+%C2%B7+Clean+%C2%B7+Integrate+%C2%B7+Explore;125%2B+years+of+Nobel+Prize+history;1%2C036+prize-level+records+integrated;3+sources+%E2%86%92+1+reliable+dataset;Turning+historical+data+into+discovery" alt="NobelScope typing animation"/></a>

<br/>

<a href="#-01--overview">Overview</a> &nbsp;•&nbsp;
<a href="#-02--research-focus">Research</a> &nbsp;•&nbsp;
<a href="#-03--data-sources">Sources</a> &nbsp;•&nbsp;
<a href="#-04--pipeline-architecture">Pipeline</a> &nbsp;•&nbsp;
<a href="#-05--the-team">Team</a> &nbsp;•&nbsp;
<a href="#-10--getting-started">Get Started</a>

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `01` — Overview

**NobelScope** is a collaborative **Data Wrangling project** exploring Nobel Prize laureates and awards from **1901 to 2026**.

We combine data from multiple sources, transform raw records into structured datasets, resolve inconsistencies, and prepare reliable data for analysis.

> 💡 Our focus is not simply collecting data — it's making data **usable**, **traceable**, and **meaningful**.

<div align="center">

<img src="https://img.shields.io/badge/PERIOD-1901%E2%80%932026-1C3F73?style=flat-square&labelColor=0B1F3A"/>
<img src="https://img.shields.io/badge/SOURCES-3-B8902F?style=flat-square&labelColor=0B1F3A"/>
<img src="https://img.shields.io/badge/INTEGRATED%20RECORDS-1,036-1C3F73?style=flat-square&labelColor=0B1F3A"/>
<img src="https://img.shields.io/badge/INTEGRITY-SHA--256-7A1F2B?style=flat-square&labelColor=0B1F3A"/>

</div>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `02` — Research Focus

<table>
<tr>
<td width="50%" valign="top">

#### 🌍 Country Analysis
Which countries have the greatest Nobel representation?

</td>
<td width="50%" valign="top">

#### 📚 Categories
How are awards distributed across prize categories?

</td>
</tr>
<tr>
<td width="50%" valign="top">

#### 👩 Gender Representation
How has representation changed throughout history?

</td>
<td width="50%" valign="top">

#### 🕰️ Age & Trends
How do laureate ages and award trends change over time?

</td>
</tr>
</table>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `03` — Data Sources

<div align="center">

| | Source | Role |
|:-:|:--|:--|
| 🏆 | **Nobel Prize API** | Official laureates and prize records |
| 🌐 | **Wikipedia** | Country-level Nobel attribution |
| 📊 | **World Bank** | Population indicators |

</div>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `04` — Pipeline Architecture

<div align="center">

<img src="https://img.shields.io/badge/01-Discovery-0B1F3A?style=for-the-badge"/>
<img src="https://img.shields.io/badge/02-Extraction-14305A?style=for-the-badge"/>
<img src="https://img.shields.io/badge/03-Transformation-1C3F73?style=for-the-badge"/>

<br/>

<img src="https://img.shields.io/badge/04-Cleaning-1C3F73?style=for-the-badge"/>
<img src="https://img.shields.io/badge/05-Integration-8C6A1C?style=for-the-badge"/>
<img src="https://img.shields.io/badge/06-Validation-B8902F?style=for-the-badge"/>

</div>

<br/>

```mermaid
flowchart LR
    A([Data Discovery]):::start --> B[Nobel API]:::source
    A --> C[World Bank]:::source
    A --> D[Wikipedia]:::source

    B --> E[Extraction &<br/>Transformation]:::process
    C --> F[Cleaning &<br/>Standardization]:::process
    D --> F

    E --> G[Integration]:::core
    F --> G

    G --> H[Validation]:::core
    H --> I([Analysis &<br/>Visualization]):::done

    classDef start fill:#0B1F3A,stroke:#B8902F,color:#FBF7EE,stroke-width:2px
    classDef source fill:#1C3F73,stroke:#8FB0E6,color:#FBF7EE
    classDef process fill:#4338CA,stroke:#E3C16F,color:#FBF7EE
    classDef core fill:#8C6A1C,stroke:#F1D98B,color:#FBF7EE
    classDef done fill:#B8902F,stroke:#E3C16F,color:#FBF7EE,stroke-width:2px
```

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `05` — The Team

<div align="center">

| | Member | Focus |
|:-:|:--|:--|
| `01` | **Aya** | Wikipedia Scraping & Text Processing |
| `02` | **Omnya Ayman** | Nobel API & Data Integration |
| `03` | **Yasmin** | Data Discovery & Profiling |
| `04` | **Malak Adel** | Data Cleaning & Country Mapping |
| `05` | **Rahma** | Date Processing, Reshaping & Visualization |
| `06` | **Malak** | Validation & Publishing |

</div>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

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

### ✨ Integration Highlights

<div align="center">

<img src="https://img.shields.io/badge/36.78%25-Population%20Match%20Rate-B8902F?style=for-the-badge&labelColor=0B1F3A"/>

<br/>

<img src="https://img.shields.io/badge/381-Matched-1C3F73?style=flat-square&labelColor=0B1F3A"/>
<img src="https://img.shields.io/badge/655-Unmatched%20(Retained)-7A1F2B?style=flat-square&labelColor=0B1F3A"/>
<img src="https://img.shields.io/badge/97-Countries%20Compared-8C6A1C?style=flat-square&labelColor=0B1F3A"/>
<img src="https://img.shields.io/badge/42-Exact%20Matches-1C3F73?style=flat-square&labelColor=0B1F3A"/>
<img src="https://img.shields.io/badge/30-Mismatches-1C3F73?style=flat-square&labelColor=0B1F3A"/>

</div>

<br/>

- **381** records matched with population data.
- **655** unmatched records retained.
- **36.78%** population matching rate.
- **97** countries included in attribution comparison.
- **42** exact matches between sources.
- **30** country attribution mismatches.

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `07` — Data Quality

We prioritize **transparency** and **reproducibility** throughout the pipeline.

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

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `08` — Visualization Roadmap

Our planned analytical outputs include:

- 📈 Nobel awards by decade and category.
- 🎂 Age at award across different categories.
- 🌍 Top countries relative to population.
- 🧹 Missingness before and after cleaning.
- 📊 Numerical distributions before and after preprocessing.
- 🔗 Source matching and unmatched record analysis.

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `09` — Project Structure

```text
NobelScope/
│
├── data/
│   ├── raw/            # Original source snapshots
│   ├── interim/        # Intermediate transformed data
│   └── processed/      # Final integrated datasets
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

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

## `10` — Getting Started

**1. Clone the repository**

```bash
git clone <repository-url>
cd NobelScope
```

**2. Install dependencies**

```bash
python -m pip install -r requirements.txt
```

**3. Run the pipeline**

```bash
python -m src.pipeline
```

**Optional commands**

```bash
# API extraction in offline mode
python -m src.api_fetch --offline

# Transformation and integration
python -m src.nobel_api_transform
python -m src.integration

# Run tests
python -m pytest -v
```

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:0A1A33,30:1C3F73,70:B8902F,100:0A1A33&height=3&section=header" width="100%"/>

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:E3C16F,45:1C3F73,100:0A1A33&height=170&section=footer&text=NobelScope&fontSize=34&fontColor=FBF7EE&fontAlignY=68&animation=fadeIn" width="100%"/>

<sub>🏅 Turning historical data into discovery.</sub>

</div>
