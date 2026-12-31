"""Pronóstico retrospectivo de crecimiento con panel y validación temporal."""
import csv
from pathlib import Path
import numpy as np

FEATURES = ("gdp_growth", "inflation", "credit_gdp", "capital_gdp")


def load_examples(panel):
    with Path(panel).open(encoding="utf-8", newline="") as f:
        records = list(csv.DictReader(f))
    by_key = {}
    for row in records:
        key = (row["country"], int(row["year"]))
        if key in by_key:
            raise ValueError("País y año duplicados")
        by_key[key] = {k: float(row[k]) if row[k] else None for k in FEATURES}
    examples = []
    for (country, year), current in sorted(by_key.items()):
        previous = by_key.get((country, year - 1))
        if previous and current["gdp_growth"] is not None and all(previous[k] is not None for k in FEATURES):
            values = [previous[k] for k in FEATURES] + [current["gdp_growth"]]
            if not np.isfinite(values).all():
                raise ValueError("Datos no finitos")
            examples.append({"country": country, "year": year, "x": values[:-1], "y": values[-1]})
    return examples


def predict(train, test, penalty=10.0):
    if not train or not test or not np.isfinite(penalty) or penalty <= 0:
        raise ValueError("Muestras y penalización positiva requeridas")
    if max(r["year"] for r in train) >= min(r["year"] for r in test):
        raise ValueError("El entrenamiento debe preceder a la evaluación")
    countries = sorted({r["country"] for r in train})
    if any(r["country"] not in countries for r in test):
        raise ValueError("País no observado en entrenamiento")
    x = np.array([r["x"] for r in train], dtype=float)
    z = np.array([r["x"] for r in test], dtype=float)
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale = np.where(scale > 0, scale, 1)

    def design(rows, values):
        effects = [[float(r["country"] == c) for c in countries[1:]] for r in rows]
        return np.column_stack([np.ones(len(rows)), np.array(effects).reshape(len(rows), -1),
                                (values - mean) / scale])

    a, b = design(train, x), design(test, z)
    y = np.array([r["y"] for r in train])
    # El intercepto y los efectos de país quedan sin penalizar.
    regularizer = np.zeros((len(FEATURES), a.shape[1]))
    regularizer[:, -len(FEATURES):] = np.eye(len(FEATURES)) * np.sqrt(penalty)
    beta = np.linalg.lstsq(np.vstack([a, regularizer]),
                           np.concatenate([y, np.zeros(len(FEATURES))]), rcond=None)[0]
    return b @ beta


def backtest(examples, start=2016, end=2024):
    results = []
    for year in range(start, end + 1):
        train = [r for r in examples if r["year"] < year]
        test = [r for r in examples if r["year"] == year]
        if not train or not test:
            continue
        predictions = predict(train, test)
        for r, pred in zip(test, predictions):
            history = [a["y"] for a in train if a["country"] == r["country"]]
            results.append({"country": r["country"], "year": year, "actual": r["y"],
                            "ridge": float(pred), "persistence": r["x"][0],
                            "country_mean": float(np.mean(history))})
    return results


def metrics(results):
    if not results:
        raise ValueError("Evaluación vacía")
    y = np.array([r["actual"] for r in results])
    return {name: {"mae": float(np.mean(np.abs(np.array([r[name] for r in results]) - y))),
                   "rmse": float(np.sqrt(np.mean((np.array([r[name] for r in results]) - y) ** 2)))}
            for name in ("ridge", "persistence", "country_mean")}
