"""Silver: Bronze rows with common codes from the Gold dimensions.

INE labels and Eurostat codes are matched to the common codes of dim_education_level,
dim_field_of_education and dim_territory. Rows whose labels have no match keep a null code;
the expectations below count them, and the acceptance query of story DF-13 must return 0.

Story DF-18 adds the row metadata agreed in the data review (owner's note, section 8.5): source frequency,
normalised reference period, target population, employment concept, field classification, residual
category, value origin and cell status. They travel with every row so no one has to read separate documents.
"""
import sys

import dlt
from pyspark.sql import functions as F

sys.path.append(spark.conf.get("source_dir"))  # noqa: F821
from parsers import normalise  # noqa: E402

norm = F.udf(normalise)

RESIDUAL_FIELDS = ["00", "99"]  # generic programmes and "not stated": shown apart (decision 3 of section 8.4)
# Eurostat flags (https://ec.europa.eu/eurostat/data/database/information): b break in series,
# d definition differs, u low reliability, p provisional, c confidential
EUROSTAT_FLAGS = [("c", "secret"), ("u", "low_reliability"), ("p", "provisional"), ("b", "break_in_series"),
                  ("d", "definition_differs")]


def _ine_metadata():
    quarterly = F.col("period_code").rlike("^T[1-4]$")
    status = F.lower(F.coalesce(F.col("data_status_name"), F.lit("")))
    return {
        "source_frequency_code": F.when(quarterly, "quarterly").otherwise("annual"),
        "reference_period_code": F.when(quarterly, F.concat("year_code", F.lit("-Q"), F.substring("period_code", 2, 1)))
                                  .otherwise(F.col("year_code")),
        "target_population_code": F.lit("total_population_by_age"),
        "employment_concept_code": F.lit("lfs_survey_es"),
        "field_classification_code": F.lit("CNED-2014/ISCED-F-2013"),
        "residual_category_flag": F.col("field_of_education_code").isin(RESIDUAL_FIELDS),
        "value_origin_code": F.lit("published"),
        "cell_status_code": F.when(F.col("secret_flag"), "secret")
                             .when(status.startswith("provisional"), "provisional").otherwise("ok"),
    }


def _eurostat_metadata():
    flag = F.coalesce(F.col("status_code"), F.lit(""))
    status = F.lit("ok")
    for letter, code in reversed(EUROSTAT_FLAGS):  # first letter in the list wins
        status = F.when(F.instr(flag, letter) > 0, code).otherwise(status)
    return {
        "source_frequency_code": F.lit("annual"),
        "reference_period_code": F.col("time_code"),
        "target_population_code": F.when(F.col("duration_code") == "Y1-3", "recent_graduates_1_3_years")
                                   .otherwise("graduates_by_years_since_graduation"),
        "employment_concept_code": F.lit("lfs_survey_eu"),
        "value_origin_code": F.lit("published"),
        "cell_status_code": status,
    }


@dlt.table(comment="INE EPA rates with common codes: one row per indicator, period, sex, age group, level and field",
           table_properties={"product": "graduate_employability", "layer": "silver"})
@dlt.expect_all({
    "education_level_mapped": "education_level_code IS NOT NULL",
    "field_of_education_mapped": "field_of_education_code IS NOT NULL",
    "territory_mapped": "territory_code IS NOT NULL",
})
def silver_ine_epa_rates():
    b = dlt.read("bronze_ine_series_values")
    lvl = dlt.read("dim_education_level").where("ine_education_level_name IS NOT NULL") \
        .select(norm("ine_education_level_name").alias("lvl_key"), "education_level_code")
    fld = dlt.read("dim_field_of_education") \
        .select(norm("ine_field_of_education_name").alias("fld_key"), "field_of_education_code")
    ter = dlt.read("dim_territory").where("ine_territory_code IS NOT NULL") \
        .select("ine_territory_code", "territory_code")
    return (b.withColumn("lvl_key", norm("ine_education_level_name"))
             .withColumn("fld_key", norm("ine_field_of_education_name"))
             .join(lvl, "lvl_key", "left").join(fld, "fld_key", "left")
             .join(ter, "ine_territory_code", "left")
             .withColumns(_ine_metadata())
             .select("source_name", "indicator_code", "territory_code", "sex_code", "age_group_code",
                     "ine_age_group_name", "education_level_code", "field_of_education_code", "year_code",
                     "period_code", "period_start_date", "reference_period_code", "source_frequency_code",
                     "target_population_code", "employment_concept_code", "field_classification_code",
                     "residual_category_flag", "value_origin_code", "data_status_name", "cell_status_code",
                     "value_pct", "secret_flag", "source_url", "citation_name", "licence_name", "extracted_at"))


@dlt.table(comment="Eurostat employment rates of recent graduates with common codes",
           table_properties={"product": "graduate_employability", "layer": "silver"})
@dlt.expect_all({
    "education_level_mapped": "education_level_code IS NOT NULL",
    "territory_mapped": "territory_code IS NOT NULL",
})
def silver_eurostat_recent_graduates():
    b = dlt.read("bronze_eurostat_values")
    lvl = dlt.read("dim_education_level").select(F.col("education_level_code").alias("isced11_code"),
                                                 "education_level_code")
    ter = dlt.read("dim_territory").select(F.col("eurostat_geo_code").alias("geo_code"), "territory_code")
    return (b.join(lvl, "isced11_code", "left").join(ter, "geo_code", "left")
             .withColumns(_eurostat_metadata())
             .select("source_name", F.lit("employment_rate_recent_graduates").alias("indicator_code"),
                     "territory_code", "sex_code", F.col("age_code").alias("age_group_code"),
                     "education_level_code", F.col("duration_code").alias("years_since_graduation_code"),
                     F.col("time_code").alias("year_code"),
                     "reference_period_code", "source_frequency_code", "target_population_code",
                     "employment_concept_code", "value_origin_code", "cell_status_code",
                     "value_pct", F.col("status_code").alias("source_flag_code"), "source_url",
                     "citation_name", "licence_name", "extracted_at"))
