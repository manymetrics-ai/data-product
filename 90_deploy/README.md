# 90_deploy

- `databricks.yml`: Declarative Automation Bundle. It deploys the job `graduate_employability_ingest` (download, then refresh of the pipeline) and the pipeline `graduate_employability_bronze` (quality gate, bronze and quarantine).
- `ci/validate.py`: checks run on every pull request (naming, glossary, product cards, contracts).

## Deploy to dev and run the ingestion once

```bash
cd 90_deploy
databricks bundle validate -t dev
databricks bundle deploy -t dev
databricks bundle run graduate_employability_ingest -t dev
```

The weekly schedule is deployed paused. Turn it on after the first manual run.

## Run the checks locally

```bash
pip install pyyaml jsonschema
python 90_deploy/ci/validate.py
```

## Dashboard

`dashboards/graduate_employability.lvdash.json` is the AI/BI dashboard of graduate_employability (story 13): four pages,
one per group of analyses (A1 to A6). Every dataset reads a metric view, so rates are never averaged.
It is deployed with the bundle (`resources.dashboards`) on the warehouse named "Serverless Starter Warehouse" and shared
only inside the Databricks account (`embed_credentials: false`). Outside the account, results are shared with the
public results page. Dataset queries name `workspace.prueba`, the dev target.
