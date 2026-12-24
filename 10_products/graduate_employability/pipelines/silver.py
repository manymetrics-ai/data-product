"""Silver: Bronze rows with common codes from the Gold dimensions.

INE labels and Eurostat codes are matched to the common codes of dim_education_level,
dim_field_of_education and dim_territory. Rows whose labels have no match keep a null code;
the expectations below count them, and the acceptance query of story DF-13 must return 0.
"""
import sys

import dlt
from pyspark.sql import functions as F

sys.path.append(spark.conf.get("source_dir"))  # noqa: F821
from parsers import normalise  # noqa: E402

norm = F.udf(normalise)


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
             .select("source_name", "indicator_code", "territory_code", "sex_code", "age_group_code",
                     "education_level_code", "field_of_education_code", "year_code", "period_code",
                     "period_start_date", "data_status_name", "value_pct", "secret_flag",
                     "source_url", "citation_name", "extracted_at"))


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
             .select("source_name", F.lit("employment_rate_recent_graduates").alias("indicator_code"),
                     "territory_code", "sex_code", F.col("age_code").alias("age_group_code"),
                     "education_level_code", "duration_code", F.col("time_code").alias("year_code"),
                     "value_pct", "status_code", "source_url", "citation_name", "extracted_at"))
