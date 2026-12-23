"""Pure Python parsers for the files in the landing Volume (no Spark needed, easy to test).

parse_ine: INE Tempus JSON (list of series, each with a Data list).
parse_eurostat: Eurostat JSON-stat 2.0 dataset.
Every row keeps the raw value; checks are applied later by the pipeline rules.
"""
import json
from datetime import datetime, timezone


def _ms_to_date(ms):
    """INE dates come as epoch milliseconds; keep only the date (UTC)."""
    if ms is None:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).date()


def parse_ine(text: str, source_name: str) -> list[dict]:
    rows = []
    for series in json.loads(text):
        for point in series.get("Data", []) or []:
            rows.append({
                "source_name": source_name,
                "series_code": series.get("COD"),
                "series_name": series.get("Nombre"),
                "unit_code": str(series.get("FK_Unidad")) if series.get("FK_Unidad") is not None else None,
                "scale_code": str(series.get("FK_Escala")) if series.get("FK_Escala") is not None else None,
                "year_code": str(point.get("Anyo")) if point.get("Anyo") is not None else None,
                "period_code": str(point.get("FK_Periodo")) if point.get("FK_Periodo") is not None else None,
                "period_start_date": _ms_to_date(point.get("Fecha")),
                "data_type_code": str(point.get("FK_TipoDato")) if point.get("FK_TipoDato") is not None else None,
                "value_pct": float(point["Valor"]) if point.get("Valor") is not None else None,
                "secret_flag": bool(point.get("Secreto", False)),
            })
    return rows


def parse_eurostat(text: str, source_name: str) -> list[dict]:
    ds = json.loads(text)
    ids, sizes = ds["id"], ds["size"]
    # position -> code for every dimension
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
