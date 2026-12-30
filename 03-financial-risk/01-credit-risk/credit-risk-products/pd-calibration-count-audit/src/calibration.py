"""Diagnóstico de calibración de conteos Bernoulli independientes."""
import numpy as np


def poisson_binomial(probabilities):
    """Distribución de la suma mediante convolución exacta en aritmética flotante."""
    p = np.asarray(probabilities, dtype=float)
    if p.ndim != 1 or not len(p) or len(p) > 2000 or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("Se requieren entre 1 y 2000 probabilidades válidas")
    mass = np.array([1.0])
    for prob in p:
        mass = np.convolve(mass, [1 - prob, prob])
    return mass / mass.sum()


def calibration(defaults, probabilities):
    y, p = np.asarray(defaults, dtype=float), np.asarray(probabilities, dtype=float)
    if y.ndim != 1 or y.shape != p.shape or not np.isin(y, [0, 1]).all():
        raise ValueError("Defaults binarios y probabilidades alineadas requeridos")
    mass = poisson_binomial(p)
    observed = int(y.sum())
    lower, upper = float(mass[:observed + 1].sum()), float(mass[observed:].sum())
    return {"n": len(p), "observed": observed, "expected": float(p.sum()),
            "variance_independent": float((p * (1 - p)).sum()),
            "brier": float(np.mean((y - p) ** 2)),
            "p_equal_tail": min(1.0, 2 * min(lower, upper))}

