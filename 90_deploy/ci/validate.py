"""Checks run on every pull request.

1. Naming: product folders, product ids and contract column names follow 00_policies/naming.yaml.
2. Glossary: every term has an id, English and Spanish labels and definitions, and a source.
3. Product cards: every odps.yaml is valid ODPS v1.1.0 and declares the ten dimensions of 00_policies/dimensions.yaml,
   each with an allowed status and non-empty evidence.
4. Contracts: every contract is valid ODCS v3.2.0; table and column names follow the naming
   convention in every layer; gold columns must reference a glossary term.
5. Every product has source and output contracts, and every port of its card points to one.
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
odps = Draft201909Validator(json.loads((ROOT / "00_policies/odps-json-schema-v1.1.0.json").read_text(encoding="utf-8")))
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

# 6. Metric views: file name with the metric_ prefix, valid YAML 1.1, source is a gold fact
mv_prefix = naming.get("metric_view_prefix", "metric_")
for mv in sorted((ROOT / "10_product").glob("*/metric_views/*.yaml")):
    rel = mv.relative_to(ROOT)
    if not mv.stem.startswith(mv_prefix) or not name_re.match(mv.stem):
        errors.append(f"{rel}: metric view name must start with '{mv_prefix}' and follow the naming convention")
    d = load(mv)
    if str(d.get("version")) != "1.1":
        errors.append(f"{rel}: metric view must use YAML specification 1.1")
    if ".fct_" not in str(d.get("source", "")):
        errors.append(f"{rel}: metric view source must be a gold fact (fct_ table)")
    if not d.get("comment"):
        errors.append(f"{rel}: metric view needs a comment")
    for m in d.get("measures", []) or []:
        if not m.get("comment") and m.get("name") != "row_cnt":
            errors.append(f"{rel}: measure '{m.get('name')}' needs a comment")
        expr = str(m.get("expr", ""))
        if expr.count("(") != expr.count(")"):
            errors.append(f"{rel}: measure '{m.get('name')}' has unbalanced parentheses")

# 1 and 3. Products
products_dir = ROOT / "10_product"
for product in sorted(p for p in products_dir.iterdir() if p.is_dir()):
    rel = product.relative_to(ROOT)
    if not name_re.match(product.name):
        errors.append(f"{rel}: folder name breaks the naming convention")
    card_path = product / "odps.yaml"
    if not card_path.exists():
        errors.append(f"{rel}: missing odps.yaml")
        continue
    card = load(card_path)
    for err in sorted(odps.iter_errors(card), key=str)[:5]:
        errors.append(f"{rel}/odps.yaml: not valid ODPS v1.1.0 at {err.json_path}: {err.message[:120]}")
    # The folder may carry a short name chosen by the owner (10_product/employability),
    # as long as the product id ends with it (graduate_employability).
    pid = card.get("id") or ""
    if pid != product.name and not pid.endswith("_" + product.name):
        errors.append(f"{rel}/odps.yaml: id must match the folder name or end with _<folder name>")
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
    contract_ids = set()
    for contract_path in sorted((product / "contracts").glob("*.yaml")):
        crel = contract_path.relative_to(ROOT)
        contract = load(contract_path)
        contract_ids.add(contract.get("id"))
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
                    cprops = {p.get("property"): p.get("value") for p in col.get("customProperties", []) or []}
                    if cprops.get("glossaryTerm") not in term_ids:
                        errors.append(f"{crel}: gold column '{name}' is not linked to a glossary term")
    layers_found = set()
    for cp in (product / "contracts").glob("*.yaml"):
        c = load(cp)
        layers_found.update(p.get("value") for p in c.get("customProperties", []) or [] if p.get("property") == "layer")
    if "bronze" not in layers_found:
        errors.append(f"{rel}: no source contract (layer bronze)")
    if "gold" not in layers_found:
        errors.append(f"{rel}: no output contract (layer gold)")
    if not card.get("inputPorts") or not card.get("outputPorts"):
        errors.append(f"{rel}/odps.yaml: input and output ports are required")
    # 5. Every port of the product card points to an existing contract
    for port in (card.get("inputPorts") or []) + (card.get("outputPorts") or []):
        if port.get("contractId") not in contract_ids:
            errors.append(f"{rel}/odps.yaml: port '{port.get('name')}' points to an unknown contract")

if errors:
    print("Checks failed:")
    for e in errors:
        print(f" - {e}")
    sys.exit(1)
print(f"All checks passed: {len(term_ids)} glossary terms, "
      f"{sum(1 for p in products_dir.iterdir() if p.is_dir())} product(s).")
