# data-product

[Versión en español](README_ES.md)

Open data products built on Databricks Free Edition, with data contracts, quality gates before bronze, governance as code and metric views.

> **Prototype.** This repository is a public prototype by manymetrics.ai. It uses only public, aggregated statistics. It is not an official statistic and it is not affiliated with any of the data publishers listed below.

## Products

| Folder | Product | Question it answers | Status |
|---|---|---|---|
| `10_product/employability` | Graduate employability | How do people with higher education fare in the labour market in Spain, by education level and field, and how does Spain compare with the EU? | In progress (first wave) |

## Data sources

Every figure is shown next to its reference period.

| Source | Role | Access | Licence and citation |
|---|---|---|---|
| INE, Labour Force Survey (EPA), quarterly tables 67562 and 67576 | Current data | INE API | CC BY 4.0. "Source: INE" |
| INE, EPA sub-sample variables, tables 65607 and 65618 | Detail by field of education | INE API | CC BY 4.0. "Source: INE" |
| Eurostat, `edat_lfse_24` | EU comparison | Eurostat API | Reuse allowed with acknowledgement. "Source: Eurostat" |
| Ministry of Science, Innovation and Universities, SIIU graduate Social Security affiliation | Complement, by degree | Download address (PC-Axis) | Reuse allowed citing "Origen de los datos: Ministerio de Ciencia, Innovación y Universidades" |

SIIU follows each graduating cohort for four years, so it always lags. It is always labelled with its cohort (currently 2019-2020, followed until 2024) and never shown as current data.

## How it is built

1. A scheduled job in Databricks calls the public APIs and stores the raw response in a landing Volume.
2. A pipeline reads the Volume and applies the source contract as expectations. Rows that fail go to quarantine with the reason; rows that pass go to bronze.
3. Silver cleans and normalises. Gold is a star schema.
4. Metric views define each figure once. They feed an AI/BI dashboard and a Genie space.
5. Every pull request runs the checks in `90_deploy/ci`: naming convention, glossary, data contracts and the ten dimensions of each product card.

## Architecture

Strategic view: where the data comes from, what the product guarantees and who uses it.

```mermaid
flowchart LR
  subgraph S["Public sources"]
    INE["INE · EPA<br/>API, quarterly and annual"]
    EUR["Eurostat · edat_lfse_24<br/>API"]
  end
  subgraph P["Data product: employability"]
    C["Data contracts (ODCS)<br/>and product card (ODPS)"]
    Q["Quality gates<br/>and quarantine"]
    M["Metric views<br/>one definition per figure"]
  end
  subgraph U["Who uses it"]
    D["AI/BI dashboard"]
    G["Genie: questions in Spanish"]
    R["Report and public page"]
  end
  INE --> C
  EUR --> C
  C --> Q --> M
  M --> D
  M --> G
  M --> R
```

Technical view: how it runs in Databricks and how every change is checked.

```mermaid
flowchart LR
  subgraph GH["GitHub"]
    PR["Pull request"] --> CI["CI · 90_deploy/ci<br/>naming, glossary, contracts,<br/>product card, measures"]
  end
  CI -- "merge, then manual deploy:<br/>databricks bundle deploy" --> BUN["Bundle · 90_deploy/databricks.yml"]
  subgraph DBX["Databricks · Unity Catalog"]
    JOB["Job employability_ingest"]
    T1["ingest_sources"] --> VOL[("Volume landing<br/>raw response + manifest")]
    VOL --> PIPE["Declarative pipeline<br/>contract as expectations"]
    PIPE --> QU[("quarantine_*")]
    PIPE --> B[("Bronze · bronze_*")] --> SI[("Silver · silver_*")] --> GO[("Gold · dim_* / fct_*")]
    GO --> MV["Metric views · metric_*"]
    MV --> GEN["Genie"]
    MV --> DASH["AI/BI"]
    HK["housekeeping<br/>keeps last 13 good downloads"] -.-> VOL
    JOB --> T1
    JOB --> PIPE
    JOB --> MV
    JOB --> HK
  end
  BUN --> JOB
```

## Report

[Graduate employability in Spain, December 2026 (PDF, in Spanish)](10_product/employability/report/employability_report_2026.pdf). Every figure comes from the metric views above.

## Repository layout

| Folder | Contents |
|---|---|
| `00_policies` | Naming convention, schema policy and the ten dimensions every product card must declare |
| `01_glossary` | Shared glossary (English and Spanish) used by every product |
| `02_ai_inventory` | AI systems used in the prototypes, with their risk classification |
| `03_project` | Backlog, schedule (Gantt) and progress of each product |
| `10_product` | One folder per data product: product card (ODPS), contracts (ODCS), pipelines and metric views |
| `90_deploy` | Declarative Automation Bundles and the CI checks |

## Standards

- Data contracts: Open Data Contract Standard (ODCS) v3.
- Product cards: Open Data Product Standard (ODPS).

## Licence

Code and documentation in this repository: [MIT](LICENSE). The data keep the licence of each source, listed above.
