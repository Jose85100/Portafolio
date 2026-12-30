"""Decisión por minimización del arrepentimiento máximo."""
import numpy as np


def minimax_regret(values, feasible=None):
    """Filas escenarios, columnas acciones. Valores mayores son preferibles."""
    v = np.asarray(values, dtype=float)
    if v.ndim != 2 or min(v.shape) < 1 or not np.isfinite(v).all():
        raise ValueError("Matriz finita de escenarios por acciones requerida")
    f = np.ones(v.shape, dtype=bool) if feasible is None else np.asarray(feasible, dtype=bool)
    if f.shape != v.shape or not f.any(axis=1).all() or not f.all(axis=0).any():
        raise ValueError("Se requiere una acción factible en todos los escenarios")
    best = np.where(f, v, -np.inf).max(axis=1)
    raw_regret = best[:, None] - v
    regret = np.where(f, raw_regret, np.nan)
    worst = np.where(f.all(axis=0), raw_regret.max(axis=0), np.inf)
    minimum = worst.min()
    return {"actions": np.flatnonzero(np.isclose(worst, minimum, rtol=1e-12, atol=1e-12)).tolist(),
            "worst_regret": float(minimum), "scenario_best": best.tolist(),
            "regret": regret, "eligible": f.all(axis=0)}

