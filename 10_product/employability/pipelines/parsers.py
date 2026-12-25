"""Pure Python parsers for the files in the landing Volume (no Spark needed, easy to test).

parse_ine: INE Tempus JSON requested with tip=AM (friendly names and MetaData per series).
parse_eurostat: Eurostat JSON-stat 2.0 dataset.
Every row keeps the raw value; checks are applied later by the pipeline rules.
"""
import json
import re
from datetime import date

INDICATORS = {
    "tasa de empleo de la poblacion": "employment_rate",
    "tasa de paro de la poblacion": "unemployment_rate",
    "tasa de actividad": "activity_rate",
}
SEXES = {"ambos sexos": "T", "hombres": "M", "mujeres": "F"}


def normalise(text):
    """Lower case, no accents, single spaces: used to match source labels."""
    if text is None:
        return None
    table = str.maketrans("áéíóúüñ", "aeiouun")
    return re.sub(r"\s+", " ", text.strip().lower().translate(table))


def age_group_code(code, name):
    if code:
        return code
    n = normalise(name) or ""
    m = re.match(r"de (\d+) a (\d+) anos", n)
    if m:
        return f"Y{m.group(1)}T{m.group(2)}"
    m = re.match(r"de (\d+) y mas anos", n)
    if m:
        return f"Y_GE{m.group(1)}"
    return "TOTAL" if n == "total" else None


def parse_ine(text: str, source_name: str) -> list[dict]:
    rows = []
    for series in json.loads(text):
        meta = {m.get("T3_Variable", "").strip(): m for m in series.get("MetaData", []) or []}
        age = meta.get("Grupos de edad") or meta.get("Semiintervalos de edad") or {}
        level = meta.get("Nivel de formación alcanzado") or {}
        field = meta.get("Sector del nivel de formación alcanzado") or {}
        data_type = (meta.get("Tipo de dato") or {}).get("Nombre")
        sex = (meta.get("Sexo") or {}).get("Nombre")
        territory = meta.get("Total Nacional") or {}
        for point in series.get("Data", []) or []:
            fecha = point.get("Fecha")
            rows.append({
                "source_name": source_name,
                "series_code": series.get("COD"),
                "series_name": series.get("Nombre"),
                "unit_name": series.get("T3_Unidad"),
                "ine_territory_code": territory.get("Codigo"),
                "ine_sex_name": sex,
                "sex_code": SEXES.get(normalise(sex)) if sex else None,
                "ine_age_group_name": age.get("Nombre"),
                "age_group_code": age_group_code(age.get("Codigo"), age.get("Nombre")) if age else "TOTAL",
                "ine_education_level_name": level.get("Nombre") if level else "Total",
                "ine_field_of_education_name": field.get("Nombre") if field else "Total",
                "ine_data_type_name": data_type,
                "indicator_code": INDICATORS.get(normalise(data_type)) if data_type else None,
                "year_code": str(point.get("Anyo")) if point.get("Anyo") is not None else None,
                "period_code": point.get("T3_Periodo"),
                "period_start_date": date.fromisoformat(fecha[:10]) if fecha else None,
                "data_status_name": point.get("T3_TipoDato"),
                "value_pct": float(point["Valor"]) if point.get("Valor") is not None else None,
                "secret_flag": bool(point.get("Secreto", False)),
            })
    return rows


def parse_eurostat(text: str, source_name: str) -> list[dict]:
    ds = json.loads(text)
    ids, sizes = ds["id"], ds["size"]
    pos_to_code = {
        d: {pos: code for code, pos in ds["dimension"][d]["category"]["index"].items()}
        for d in ids
    }
    status = ds.get("status", {}) or {}
    rows = []
    for key, value in ds.get("value", {}).items():
        k = int(key)
        coords = {}
        for d, size in zip(reversed(ids), reversed(sizes)):
            coords[d] = pos_to_code[d][k % size]
            k //= size
        rows.append({
            "source_name": source_name,
            "freq_code": coords.get("freq"),
            "geo_code": coords.get("geo"),
            "time_code": coords.get("time"),
            "isced11_code": coords.get("isced11"),
            "sex_code": coords.get("sex"),
            "age_code": coords.get("age"),
            "duration_code": coords.get("duration"),
            "unit_code": coords.get("unit"),
            "value_pct": float(value) if value is not None else None,
            "status_code": status.get(key),
        })
    return rows
