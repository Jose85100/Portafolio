"""Construcción reproducible del panel WDI desde respuestas preservadas."""
import csv
import json
import math
from pathlib import Path

COUNTRIES = ("COL", "BRA", "CHL", "MEX", "PER", "ECU")
INDICATORS = {
    "gdp_growth": "NY.GDP.MKTP.KD.ZG",
    "inflation": "FP.CPI.TOTL.ZG",
    "credit_gdp": "FS.AST.PRVT.GD.ZS",
    "capital_gdp": "NE.GDI.TOTL.ZS",
}


def build_panel(snapshot):
    snapshot = Path(snapshot)
    rows = {(c, y): {"country": c, "year": y} for c in COUNTRIES for y in range(2000, 2025)}
    for name, code in INDICATORS.items():
        metadata, records = json.loads((snapshot / "raw" / (code + ".json")).read_text())
        if int(metadata["pages"]) != 1:
            raise ValueError("Respuesta incompleta por paginación")
        seen = set()
        for record in records:
            key = (record["countryiso3code"], int(record["date"]))
            if key not in rows or key in seen or record["indicator"]["id"] != code:
                raise ValueError("Registro inesperado o duplicado")
            seen.add(key)
            value = record["value"]
            if value is not None and not math.isfinite(float(value)):
                raise ValueError("Valor no finito")
            rows[key][name] = value
        if len(seen) != len(rows):
            raise ValueError("Faltan registros de la respuesta, incluso nulos")
    destination = snapshot / "panel.csv"
    with destination.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=["country", "year", *INDICATORS])
        writer.writeheader()
        writer.writerows(rows[k] for k in sorted(rows))
    return destination
