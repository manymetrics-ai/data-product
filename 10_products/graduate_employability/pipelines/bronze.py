"""Lakeflow declarative pipeline: landing Volume -> quality gate -> bronze or quarantine.

For the latest file of each source in the landing Volume the pipeline joins its manifest.json (source, url,
licence, citation, extracted_at), parses it, evaluates the rules below and routes each row:
  - every rule passes  -> bronze_* table
  - any rule fails     -> quarantine_* table, with the failed rules in failed_rules_name
The same rules are also declared as expectations (warn) so their pass rates appear in the
pipeline event log. In story DF-14 the rules move to the ODCS contract of each source.
"""
import sys

import dlt
from pyspark.sql import functions as F
from pyspark.sql.types import (BooleanType, DateType, DoubleType, StringType, StructField,
                               StructType)

LANDING = spark.conf.get("landing_path")  # noqa: F821 (spark is provided by the pipeline)
sys.path.append(spark.conf.get("source_dir"))  # noqa: F821 folder of this file, set in the bundle
from parsers import parse_eurostat, parse_ine  # noqa: E402

INE_SOURCES = [
    "ine_epa_employment_rate_quarterly",
    "ine_epa_unemployment_rate_quarterly",
    "ine_epa_activity_rate_by_field",
    "ine_epa_unemployment_rate_by_field",
]
EUROSTAT_SOURCES = ["eurostat_recent_graduates_employment"]

INE_SCHEMA = StructType([
    StructField("source_name", StringType()), StructField("series_code", StringType()),
    StructField("series_name", StringType()), StructField("unit_name", StringType()),
    StructField("ine_territory_code", StringType()), StructField("ine_sex_name", StringType()),
    StructField("sex_code", StringType()), StructField("ine_age_group_name", StringType()),
    StructField("age_group_code", StringType()), StructField("ine_education_level_name", StringType()),
    StructField("ine_field_of_education_name", StringType()), StructField("ine_data_type_name", StringType()),
    StructField("indicator_code", StringType()), StructField("year_code", StringType()),
    StructField("period_code", StringType()), StructField("period_start_date", DateType()),
    StructField("data_status_name", StringType()), StructField("value_pct", DoubleType()),
    StructField("secret_flag", BooleanType()),
])
EUROSTAT_SCHEMA = StructType([
    StructField("source_name", StringType()), StructField("freq_code", StringType()),
    StructField("geo_code", StringType()), StructField("time_code", StringType()),
    StructField("isced11_code", StringType()), StructField("sex_code", StringType()),
    StructField("age_code", StringType()), StructField("duration_code", StringType()),
    StructField("unit_code", StringType()), StructField("value_pct", DoubleType()),
    StructField("status_code", StringType()),
])

# Rule name -> SQL condition that must be TRUE for a valid row
INE_RULES = {
    "manifest_ok": "manifest_ok_flag = true",
    "extracted_at_present": "extracted_at IS NOT NULL",
    "series_name_present": "series_name IS NOT NULL",
    "indicator_known": "indicator_code IS NOT NULL",
    "sex_known": "sex_code IS NOT NULL",
    "age_group_known": "age_group_code IS NOT NULL",
    "year_in_range": "CAST(year_code AS INT) BETWEEN 2000 AND 2100",
    "value_present_unless_secret": "value_pct IS NOT NULL OR secret_flag = true",
    "rate_between_0_and_100": "value_pct IS NULL OR value_pct BETWEEN 0 AND 100",
}
EUROSTAT_RULES = {
    "manifest_ok": "manifest_ok_flag = true",
    "extracted_at_present": "extracted_at IS NOT NULL",
    "geo_present": "geo_code IS NOT NULL",
    "time_is_year": "time_code RLIKE '^[0-9]{4}$'",
    "value_present": "value_pct IS NOT NULL",
    "rate_between_0_and_100": "value_pct IS NULL OR value_pct BETWEEN 0 AND 100",
}


def _files(sources, data_file):
    """Read the latest data file of each source (each file is a full snapshot)."""
    rows = []
    for name in sources:
        try:
            files = spark.read.text(f"{LANDING}/{name}/*/{data_file}", wholetext=True) \
                .select("value", F.col("_metadata.file_path").alias("file_path")).collect()  # noqa: F821
        except Exception:  # no file yet for this source
            continue
        if files:
            latest = max(files, key=lambda f: f["file_path"])  # folders are named by run date
            rows.append((name, latest["file_path"], latest["value"]))
    return rows


MANIFEST_SCHEMA = StructType([
    StructField("source_name", StringType()), StructField("publisher", StringType()),
    StructField("url", StringType()), StructField("licence", StringType()),
    StructField("citation", StringType()), StructField("extracted_at", StringType()),
    StructField("http_status", StringType()), StructField("bytes", StringType()),
    StructField("sha256", StringType()), StructField("ok", BooleanType()),
])


def _manifests():
    # Spark skips files whose name starts with "_" or ".", so the manifest is manifest.json
    return (spark.read.schema(MANIFEST_SCHEMA).option("multiLine", True)  # noqa: F821
            .json(f"{LANDING}/*/*/manifest.json")
            .select(F.regexp_replace(F.col("_metadata.file_path"), "/manifest.json$", "").alias("run_dir"),
                    F.col("url").alias("source_url"),
                    F.col("licence").alias("licence_name"),
                    F.col("citation").alias("citation_name"),
                    F.to_timestamp("extracted_at").alias("extracted_at"),
                    F.col("ok").alias("manifest_ok_flag"),
                    F.col("sha256").alias("content_sha256_code")))


def _staged(sources, parser, schema):
    parsed = []
    for name, path, text in _files(sources, "data.json"):
        for r in parser(text, name):
            r["file_path"] = path
            parsed.append(r)
    full_schema = StructType(schema.fields + [StructField("file_path", StringType())])
    df = spark.createDataFrame(parsed, full_schema)  # noqa: F821
    df = df.withColumn("run_dir", F.regexp_replace("file_path", "/data.json$", ""))
    return (df.join(_manifests(), "run_dir", "left")
            .withColumnRenamed("file_path", "source_file_name").drop("run_dir"))


def _with_failed_rules(df, rules):
    checks = [F.when(~F.coalesce(F.expr(cond), F.lit(False)), F.lit(name)) for name, cond in rules.items()]
    return df.withColumn("failed_rules_name", F.array_compact(F.array(*checks)))


# ---------- INE ----------
@dlt.view(comment="INE rows parsed from the landing Volume, before the quality gate")
@dlt.expect_all(INE_RULES)
def stg_ine_series_values():
    return _with_failed_rules(_staged(INE_SOURCES, parse_ine, INE_SCHEMA), INE_RULES)


@dlt.table(comment="INE rows that pass every rule of the quality gate",
           table_properties={"product": "graduate_employability", "layer": "bronze"})
def bronze_ine_series_values():
    return dlt.read("stg_ine_series_values").where(F.size("failed_rules_name") == 0).drop("failed_rules_name")


@dlt.table(comment="INE rows that fail at least one rule, with the failed rules",
           table_properties={"product": "graduate_employability", "layer": "quarantine"})
def quarantine_ine_series_values():
    return dlt.read("stg_ine_series_values").where(F.size("failed_rules_name") > 0)


# ---------- Eurostat ----------
@dlt.view(comment="Eurostat rows parsed from the landing Volume, before the quality gate")
@dlt.expect_all(EUROSTAT_RULES)
def stg_eurostat_values():
    return _with_failed_rules(_staged(EUROSTAT_SOURCES, parse_eurostat, EUROSTAT_SCHEMA), EUROSTAT_RULES)


@dlt.table(comment="Eurostat rows that pass every rule of the quality gate",
           table_properties={"product": "graduate_employability", "layer": "bronze"})
def bronze_eurostat_values():
    return dlt.read("stg_eurostat_values").where(F.size("failed_rules_name") == 0).drop("failed_rules_name")


@dlt.table(comment="Eurostat rows that fail at least one rule, with the failed rules",
           table_properties={"product": "graduate_employability", "layer": "quarantine"})
def quarantine_eurostat_values():
    return dlt.read("stg_eurostat_values").where(F.size("failed_rules_name") > 0)
