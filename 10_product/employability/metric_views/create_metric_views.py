"""Create or replace the metric views of graduate_employability (story DF-18, second part).

Each metric_*.yaml file in this folder is a Unity Catalog metric view definition (YAML specification 1.1).
${catalog} and ${schema} are replaced with the values of the target, then the view is created with
CREATE OR REPLACE VIEW ... WITH METRICS LANGUAGE YAML. Runs as the last task of the ingest job.
"""
import argparse
import glob
import os

from pyspark.sql import SparkSession


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True)
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--schema", required=True)
    args = parser.parse_args()
    spark = SparkSession.builder.getOrCreate()
    files = sorted(glob.glob(os.path.join(args.dir, "metric_*.yaml")))
    if not files:
        raise RuntimeError(f"No metric view definitions in {args.dir}")
    for path in files:
        name = os.path.splitext(os.path.basename(path))[0]
        with open(path, encoding="utf-8") as f:
            body = f.read().replace("${catalog}", args.catalog).replace("${schema}", args.schema)
        if "$$" in body:
            raise RuntimeError(f"{name}: the definition cannot contain $$")
        target = f"{args.catalog}.{args.schema}.{name}"
        spark.sql(f"CREATE OR REPLACE VIEW {target} WITH METRICS LANGUAGE YAML AS $$\n{body}\n$$")
        print(f"created {target}")


if __name__ == "__main__":
    main()
