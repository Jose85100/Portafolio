"""Normaliza fechas de vigencia de la TRM publicada por la SFC."""
import csv
import json
import math
from datetime import date
from pathlib import Path


def build_series(snapshot):
    snapshot = Path(snapshot)
    records = json.loads((snapshot / "raw.json").read_text())
    rows = []
    for r in records:
        start, end = date.fromisoformat(r["vigenciadesde"][:10]), date.fromisoformat(r["vigenciahasta"][:10])
        value = float(r["valor"])
        if not math.isfinite(value) or value <= 0 or end < start:
            raise ValueError("TRM o vigencia inválida")
        rows.append((start.isoformat(), end.isoformat(), value))
    rows.sort()
    if not rows or len({r[0] for r in rows}) != len(rows):
        raise ValueError("Fechas de inicio vacías o duplicadas")
    if any(a[1] >= b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("Vigencias superpuestas")
    destination = snapshot / "trm.csv"
    with destination.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["effective_from", "effective_to", "cop_per_usd"])
        writer.writerows(rows)
    return destination
