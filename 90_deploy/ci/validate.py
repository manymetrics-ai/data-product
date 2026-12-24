"""Checks run on every pull request.

1. Naming: product folders, product ids and contract column names follow 00_policies/naming.yaml.
2. Glossary: every term has an id, English and Spanish labels and definitions, and a source.
3. Product cards: every odps.yaml declares the ten dimensions of 00_policies/dimensions.yaml,
   each with an allowed status and non-empty evidence.
4. Contracts: every contract is valid ODCS v3.2.0; table and column names follow the naming
   convention in every layer; gold columns must reference a glossary term.
Exit code 1 if any check fails.
"""
import json
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft201909Validator

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []


def load(path: Path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        errors.append(f"{path.relative_to(ROOT)}: invalid YAML ({exc})")
        return {}


naming = load(ROOT / "00_policies/naming.yaml")
name_re = re.compile(naming.get("pattern", r"^[a-z][a-z0-9_]*$"))
suffixes = tuple(naming.get("column_suffixes", {}).keys())
exceptions = set(naming.get("column_exceptions", []))
layer_prefixes = {v: k for k, v in naming.get("layer_table_prefixes", {}).items()}
odcs = Draft201909Validator(json.loads((ROOT / "00_policies/odcs-json-schema-v3.2.0.json").read_text(encoding="utf-8")))
dims_policy = load(ROOT / "00_policies/dimensions.yaml")
dimensions = list(dims_policy.get("dimensions", {}).keys())
status_values = set(dims_policy.get("status_values", []))

# 2. Glossary
glossary = load(ROOT / "01_glossary/terms.yaml")
term_ids = set()
for term in glossary.get("terms", []):
    tid = term.get("id", "<no id>")
    if not name_re.match(str(tid)):
        errors.append(f"glossary: term id '{tid}' breaks the naming convention")
    if tid in term_ids:
        errors.append(f"glossary: duplicate term id '{tid}'")
    term_ids.add(tid)
    for field in ("label", "definition"):
        for lang in ("en", "es"):
            if not (term.get(field) or {}).get(lang):
                errors.append(f"glossary: term '{tid}' has no {field} in '{lang}'")
    if not term.get("source"):
        errors.append(f"glossary: term '{tid}' has no source")

# 1 and 3. Products
products_dir = ROOT / "10_products"
for product in sorted(p for p in products_dir.iterdir() if p.is_dir()):
    rel = product.relative_to(ROOT)
    if not name_re.match(product.name):
        errors.append(f"{rel}: folder name breaks the naming convention")
    card_path = product / "odps.yaml"
    if not card_path.exists():
        errors.append(f"{rel}: missing odps.yaml")
        continue
    card = load(card_path)
    if card.get("id") != product.name:
        errors.append(f"{rel}/odps.yaml: id must match the folder name")
    props = {p.get("property"): p.get("value") or {} for p in card.get("customProperties", [])}
    for dim in dimensions:
        value = props.get(dim)
        if value is None:
            errors.append(f"{rel}/odps.yaml: dimension '{dim}' is missing")
            continue
        if value.get("status") not in status_values:
            errors.append(f"{rel}/odps.yaml: dimension '{dim}' has an invalid status")
        if not value.get("evidence"):
            errors.append(f"{rel}/odps.yaml: dimension '{dim}' has no evidence")

    # 4. Contracts: valid ODCS, naming convention in every layer, glossary terms in Gold
    for contract_path in sorted((product / "contracts").glob("*.yaml")):
        crel = contract_path.relative_to(ROOT)
        contract = load(contract_path)
        for err in sorted(odcs.iter_errors(contract), key=str)[:5]:
            errors.append(f"{crel}: not valid ODCS v3.2.0 at {err.json_path}: {err.message[:120]}")
        props = {p.get("property"): p.get("value") for p in contract.get("customProperties", []) or []}
        layer = props.get("layer")
        for schema in contract.get("schema", []):
            table = schema.get("physicalName") or schema.get("name", "")
            prefix = layer_prefixes.get(layer)
            if layer == "gold" and not table.startswith(("dim_", "fct_")):
                errors.append(f"{crel}: gold table '{table}' must start with dim_ or fct_")
            elif prefix and not table.startswith(prefix):
                errors.append(f"{crel}: {layer} table '{table}' must start with {prefix}")
            for col in schema.get("properties", []):
                name = col.get("name", "")
                if not name_re.match(name):
                    errors.append(f"{crel}: column '{name}' breaks the naming convention")
                if name not in exceptions and not name.endswith(suffixes):
                    errors.append(f"{crel}: column '{name}' has no allowed suffix")
                if layer == "gold" and name not in exceptions:
                    term = col.get("businessName") or col.get("glossary_term")
                    if term not in term_ids:
                        errors.append(f"{crel}: gold column '{name}' is not linked to a glossary term")

if errors:
    print("Checks failed:")
    for e in errors:
        print(f" - {e}")
    sys.exit(1)
print(f"All checks passed: {len(term_ids)} glossary terms, "
      f"{sum(1 for p in products_dir.iterdir() if p.is_dir())} product(s).")
