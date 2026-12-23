# 90_deploy

- `ci/validate.py`: checks run on every pull request (naming, glossary, product cards, contracts).
- Declarative Automation Bundles for the ingestion job and pipelines are added with story DF-11.

Run the checks locally:

```bash
pip install pyyaml
python 90_deploy/ci/validate.py
```
