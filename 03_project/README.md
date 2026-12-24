# Project plan

Backlog and schedule of the data products in this repository. The working backlog lives in Jira; this page is a copy updated at the end of each working day.

Last update: 2026-12-24. Effort is estimated in hours; a story is done when its acceptance criterion is met.

## Progress

| Product | Done | Total | Progress |
|---|---|---|---|
| graduate_employability | 67 h (stories 1 to 14 and 17) | 81 h | 83 % |
| Insurance Data Product (planned) | 0 h | 46 h | 0 % |
| All | 67 h | 127 h | 53 % |

## graduate_employability

```mermaid
gantt
  title graduate_employability
  dateFormat YYYY-MM-DD
  axisFormat %d/%m
  excludes 2026-12-25, 2027-01-01, 2027-01-06
  section E1 Preparation
  1 Verify sources            :done, t1, 2026-12-23, 1d
  2 Workspace tests           :done, t2, 2026-12-23, 1d
  3 Repository and CI         :done, t3, 2026-12-23, 1d
  section E2 Ingestion
  4 Download sources          :done, t4, 2026-12-23, 1d
  5 Pipeline with expectations :done, t5, 2026-12-23, 1d
  6 Dimensions                :done, t6, 2026-12-24, 1d
  section E3 Contract
  7 Source contracts          :done, t7, 2026-12-24, 1d
  8 Output contracts and card :done, t8, 2026-12-24, 1d
  9 Governance CI             :done, t9, 2026-12-24, 1d
  10 Codes and glossary       :done, t10, 2026-12-24, 1d
  section E4 Product
  17 Data and crossings review :done, t17, 2026-12-24, 1d
  11 Gold tables and metric views :done, t11, 2026-12-24, 1d
  section E5 Benchmarking
  12 Spain vs EU :done, t12, 2026-12-24, 1d
  section E6 Consumption
  13 Dashboard                :done, t13, 2026-12-24, 1d
  14 Genie space              :done, t14, 2026-12-24, 1d
  19 Public results page      :t19, 2027-01-09, 2d
  section E7 Rehearsal
  15 Rehearsal and short video :t15, 2027-01-10, 1d
  16 Presentation script      :t16, 2027-01-10, 1d
  18 Executive report         :t18, 2027-01-09, 2d
  First presentation          :milestone, m1, 2027-01-11, 0d
```

| # | Epic | Story | Acceptance criterion | Hours | Due | Status |
|---|---|---|---|---|---|---|
| 1 | E1 | Verify coverage, format and licence of each source | Source table with no pending items | 4 | 24/12 | Done 23/12 |
| 2 | E1 | Test catalogs, bundles, file upload and service principals in the workspace | Tests documented | 4 | 26/12 | Done 23/12 |
| 3 | E1 | Repository with READMEs, glossary, policies and CI | CI runs on every pull request | 8 | 27/12 | Done 23/12 |
| 4 | E2 | Download INE, Eurostat and SIIU into the landing Volume automatically | Files with source and extraction date | 6 | 29/12 | Done 23/12 (SIIU pending its download address) |
| 5 | E2 | Pipeline with expectations and quarantine before bronze | Failing rows in quarantine with their reason | 6 | 31/12 | Done 23/12 |
| 6 | E2 | Education, degree and territory dimensions | Every level and field in the facts has a match | 8 | 02/01 | Done 24/12 (degree dimension waits for SIIU) |
| 7 | E3 | One contract per source | Contracts valid against the ODCS JSON Schema | 3 | 03/01 | Done 24/12 |
| 8 | E3 | Output contracts and ODPS card with the ten dimensions | CI validates contract and card | 4 | 03/01 | Done 24/12 |
| 9 | E3 | CI rejects changes without contract, dimensions or glossary term | An incomplete change fails in CI | 3 | 04/01 | Done 24/12 |
| 10 | E3 | Standard codes and glossary terms on every gold column | 100 % of gold columns with a code or term | 2 | 04/01 | Done 24/12 |
| 11 | E4 | Gold tables and metric views (EPA and SIIU) | Control queries match the source | 8 | 07/01 | Done 24/12 (SIIU when enabled) |
| 12 | E5 | Compare Spain with the EU (Bachelor with Master out of v1: depends on SIIU) | Three comparisons verified against Gold | 2 | 08/01 | Done 24/12 |
| 13 | E6 | Published dashboard | Visible with the publisher's permissions | 4 | 09/01 | Done 24/12 |
| 14 | E6 | Genie space | Six test questions match the control queries | 4 | 09/01 | Done 24/12 |
| 15 | E7 | Rehearsal and short video | Video of 60 to 90 seconds (presentation standard for executives) | 3 | 10/01 | To do |
| 16 | E7 | Presentation script | Script reviewed | 1 | 10/01 | To do |
| 17 | E4 | Data and crossings review with the owner | Owner's decision recorded before the dimensions are extended | 1 | 24/12 | Done 24/12 |
| 18 | E7 | Executive report: document, one-page summary and deck from one source | Every figure with its period and source | 6 | 10/01 | To do |
| 19 | E6 | Public results page: analyses, verified Genie questions and product card, open to anyone | Same figures as the executive report | 4 | 10/01 | To do |

## Insurance Data Product (planned)

Benchmark of insurers from their public Solvency and Financial Condition Reports (template S.05.01) and EIOPA statistics. Starts on 2027-01-12.

```mermaid
gantt
  title Insurance Data Product
  dateFormat YYYY-MM-DD
  axisFormat %d/%m
  section E1 Sources
  1 Entities, years and reports :t1, 2027-01-12, 1d
  2 Terms of use              :t2, 2027-01-12, 1d
  section E2 Ingestion and extraction
  3 Extract S.05.01 with AI and manual review :t3, 2027-01-13, 3d
  4 EIOPA statistics with expectations :t4, 2027-01-15, 1d
  section E3 Contract
  5 Contracts and product card :t5, 2027-01-16, 1d
  6 Solvency II lines of business and glossary :t6, 2027-01-16, 1d
  section E4 Product
  11 Data and crossings review :t11, 2027-01-15, 1d
  7 Gold tables and metric views :t7, 2027-01-19, 2d
  section E5 Consumption
  8 Dashboard                 :t8, 2027-01-21, 2d
  9 Genie space               :t9, 2027-01-21, 2d
  section E6 Delivery
  10 README and short video   :t10, 2027-01-23, 1d
```

| # | Epic | Story | Acceptance criterion | Hours | Due | Status |
|---|---|---|---|---|---|---|
| 1 | E1 | Fix entities and years and locate their reports | List of entities, years and links | 3 | 12/01 | To do |
| 2 | E1 | Check terms of use of the reports and of EIOPA | Licence and citation of each source | 3 | 12/01 | To do |
| 3 | E2 | Extract S.05.01 from each report with AI and manual review | Extracted figures match the PDFs | 10 | 15/01 | To do |
| 4 | E2 | EIOPA statistics loaded automatically with expectations | Data in bronze; errors in quarantine | 2 | 15/01 | To do |
| 5 | E3 | Source and product contracts and ODPS card | CI validates contracts and card | 5 | 16/01 | To do |
| 6 | E3 | Solvency II lines of business as common codes and glossary terms | 100 % of gold columns with a code or term | 3 | 16/01 | To do |
| 7 | E4 | Gold tables and the two benchmark metric views | Control queries match; each indicator for the focus entity and for the rest of the market | 8 | 20/01 | To do |
| 8 | E5 | Benchmark dashboard | Published with the publisher's permissions | 4 | 22/01 | To do |
| 9 | E5 | Genie space | Five correct test questions | 4 | 22/01 | To do |
| 10 | E6 | README and short video | Video under 3 minutes | 3 | 23/01 | To do |
| 11 | E4 | Data and crossings review with the owner | Owner's decision recorded before the gold tables | 1 | 15/01 | To do |
