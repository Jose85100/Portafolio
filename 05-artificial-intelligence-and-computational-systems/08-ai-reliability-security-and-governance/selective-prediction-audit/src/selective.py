"""Evaluación de predicción binaria con abstención."""
import math


def selective_metrics(labels, probabilities, threshold=0.8):
    """Mide cobertura y error entre predicciones aceptadas."""
    y, p = list(labels), list(probabilities)
    if not y or len(y) != len(p) or any(v not in (0, 1) for v in y):
        raise ValueError("Etiquetas binarias no vacías y alineadas requeridas")
    if not math.isfinite(threshold) or not 0.5 <= threshold <= 1:
        raise ValueError("El umbral debe estar entre 0.5 y 1")
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in p):
        raise ValueError("Probabilidades fuera de [0,1]")
    accepted = [i for i, v in enumerate(p) if max(v, 1 - v) >= threshold]
    errors = sum(int(p[i] >= .5) != y[i] for i in accepted)
    return dict(n=len(y), accepted=len(accepted), coverage=len(accepted) / len(y),
                selective_risk=errors / len(accepted) if accepted else None,
                brier=sum((v - label) ** 2 for v, label in zip(p, y)) / len(y))
