"""Gold facts of graduate_employability, built to the output contract (contracts/output_gold.odcs.yaml).

Three facts, one per grain, never mixed (decisions of the data review, owner's note section 8.4):
  - fct_labour_rates_quarterly: EPA quarterly rates by education level (current data)
  - fct_labour_rates_by_field_annual: EPA annual rates by field of education, employment rate derived
  - fct_recent_graduates_employment_annual: Eurostat employment rate of graduates (Spain and EU-27)
Row rules come from the output contract and run as expectations (warn), so their pass rates are in the
event log. Table-level rules of the contract (one row per grain) are checked afterwards with SQL.
"""
import os

import dlt
import yaml
from pyspark.sql import functions as F

CONTRACTS = os.path.join(os.path.dirname(spark.conf.get("source_dir")), "contracts")  # noqa: F821
RULE_ENGINE = "databricks-lakeflow-expectations"
PROPS = {"product": "graduate_employability", "layer": "gold"}
DERIVATION = "activity_rate_pct * (1 - unemployment_rate_pct / 100)"


def _rules(table):
    with open(os.path.join(CONTRACTS, "output_gold.odcs.yaml"), encoding="utf-8") as f:
        contract = yaml.safe_load(f)
    return {q["name"]: q["implementation"]
            for obj in contract.get("schema", []) if obj.get("name") == table
            for q in obj.get("quality", []) or [] if q.get("engine") == RULE_ENGINE}


@dlt.table(comment="Quarterly employment and unemployment rates by education level (EPA, current data)",
           table_properties=PROPS)
@dlt.expect_all(_rules("fct_labour_rates_quarterly"))
def fct_labour_rates_quarterly():
    s = dlt.read("silver_ine_epa_rates").where("source_frequency_code = 'quarterly'")
    return s.select(
        "indicator_code", "period_start_date", "year_code", "period_code", "reference_period_code",
        "territory_code", "sex_code", "age_group_code", "ine_age_group_name", "education_level_code",
        F.col("value_pct").alias("rate_pct"), "source_frequency_code", "target_population_code",
        "employment_concept_code", "value_origin_code", F.lit(None).cast("string").alias("derivation_formula_name"),
        "cell_status_code", "citation_name", "licence_name")


@dlt.table(comment="Annual activity, unemployment and employment rates by field of education (EPA sub-sample); "
                   "employment rate derived as " + DERIVATION,
           table_properties=PROPS)
@dlt.expect_all(_rules("fct_labour_rates_by_field_annual"))
def fct_labour_rates_by_field_annual():
    s = dlt.read("silver_ine_epa_rates").where("source_frequency_code = 'annual'")
    keys = ["year_code", "reference_period_code", "territory_code", "sex_code", "age_group_code",
            "ine_age_group_name", "field_of_education_code", "field_classification_code",
            "residual_category_flag", "target_population_code", "employment_concept_code",
            "citation_name", "licence_name"]

    def rate(indicator, alias):
        return (s.where(F.col("indicator_code") == indicator)
                 .select(*keys, F.col("value_pct").alias(alias), F.col("cell_status_code").alias(alias + "_status")))

    act = rate("activity_rate", "activity_rate_pct")
    unemp = rate("unemployment_rate", "unemployment_rate_pct")
    j = act.join(unemp, keys, "full")
    # Null if any input is missing, never 0 (decision 4 of section 8.4)
    employment = F.round(F.col("activity_rate_pct") * (1 - F.col("unemployment_rate_pct") / 100), 2)
    worst = F.coalesce(
        F.when((F.col("activity_rate_pct_status") == "secret") | (F.col("unemployment_rate_pct_status") == "secret"),
               "secret"),
        F.when((F.col("activity_rate_pct_status") == "provisional")
               | (F.col("unemployment_rate_pct_status") == "provisional"), "provisional"),
        F.when(F.col("activity_rate_pct").isNull() | F.col("unemployment_rate_pct").isNull(), "not_applicable"),
        F.lit("ok"))
    return j.select(
        *keys, "activity_rate_pct", "unemployment_rate_pct", employment.alias("employment_rate_pct"),
        F.lit("annual").alias("source_frequency_code"), F.lit("derived").alias("value_origin_code"),
        F.lit(DERIVATION).alias("derivation_formula_name"), worst.alias("cell_status_code"))


@dlt.table(comment="Annual employment rate of graduates by years since graduation (Eurostat edat_lfse_24)",
           table_properties=PROPS)
@dlt.expect_all(_rules("fct_recent_graduates_employment_annual"))
def fct_recent_graduates_employment_annual():
    # Years-since-graduation bands overlap (up to 3, more than 3, up to 5...): never add or average across them
    s = dlt.read("silver_eurostat_recent_graduates")
    return s.select(
        "year_code", "reference_period_code", "territory_code", "sex_code", "age_group_code",
        "education_level_code", "years_since_graduation_code", F.col("value_pct").alias("employment_rate_pct"),
        "source_frequency_code", "target_population_code", "employment_concept_code", "value_origin_code",
        F.lit(None).cast("string").alias("derivation_formula_name"), "cell_status_code", "source_flag_code",
        "citation_name", "licence_name")
