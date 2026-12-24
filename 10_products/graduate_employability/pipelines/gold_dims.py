"""Gold dimensions loaded from the reference CSV files of the product (code as data)."""
import csv
import os

import dlt

REF = os.path.join(os.path.dirname(spark.conf.get("source_dir")), "reference")  # noqa: F821


def _csv(name):
    with open(os.path.join(REF, name), encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames
        rows = [tuple(r[c] if r[c] != "" else None for c in columns) for r in reader]
    schema = ", ".join(f"{c} string" for c in columns)  # every reference column is text
    return spark.createDataFrame(rows, schema)  # noqa: F821


@dlt.table(comment="Education levels: ISCED 2011 groups as Eurostat codes them, with the INE label they map",
           table_properties={"product": "graduate_employability", "layer": "gold"})
def dim_education_level():
    return _csv("education_level.csv")


@dlt.table(comment="Fields of education: ISCED-F 2013 broad fields, with the INE label they map",
           table_properties={"product": "graduate_employability", "layer": "gold"})
def dim_field_of_education():
    return _csv("field_of_education.csv")


@dlt.table(comment="Territories: Eurostat country codes, with the INE territory code",
           table_properties={"product": "graduate_employability", "layer": "gold"})
def dim_territory():
    return _csv("territory.csv")
