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
