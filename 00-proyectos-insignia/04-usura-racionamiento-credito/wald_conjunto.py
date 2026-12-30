"""Prueba Wald conjunta para restricciones lineales ya evaluadas."""
import numpy as np
from scipy.stats import chi2


def wald_conjunto(coef, cov):
    beta = np.asarray(coef, dtype=float)
    V = np.asarray(cov, dtype=float)
    if beta.ndim != 1 or not len(beta) or V.shape != (len(beta), len(beta)):
        raise ValueError("Dimensiones inválidas para la prueba Wald")
    if not np.isfinite(beta).all() or not np.isfinite(V).all() or not np.allclose(V, V.T):
        raise ValueError("Covarianza o coeficientes inválidos")
    if np.linalg.matrix_rank(V) < len(beta) or np.linalg.eigvalsh(V).min() <= 0:
        raise ValueError("Covarianza singular o no positiva definida")
    statistic = float(beta @ np.linalg.solve(V, beta))
    return {"chi2": statistic, "gl": len(beta), "p": float(chi2.sf(statistic, len(beta)))}
