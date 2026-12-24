# Metric views

One metric view per Gold fact, never one for all: each fact has its own grain (quarter, year, years since graduation),
and mixing them would repeat values. Created by `create_metric_views.py`, the last task of the ingest job.

| Metric view | Fact | Analyses |
|---|---|---|
| `metric_labour_rates_quarterly` | `fct_labour_rates_quarterly` | A1 current situation, A2 trend, A4 advantage of higher education |
| `metric_labour_rates_by_field_annual` | `fct_labour_rates_by_field_annual` | A3 ranking by field, A6 gender gap |
| `metric_recent_graduates_employment_annual` | `fct_recent_graduates_employment_annual` | A5 Spain and EU-27 |

**Rates are never averaged.** Every rate measure returns a value only when the query fixes one row of the fact
(`COUNT(1) = 1`); otherwise it returns NULL. Gaps (higher education minus upper secondary, women minus men,
Spain minus EU-27) are measures of their own, computed from the two rows they compare.

**Years since graduation.** The Eurostat bands overlap (`Y_LE3` contains `Y1-3`), so the band is a mandatory filter.

Names follow `00_policies/naming.yaml`: prefix `metric_`.
