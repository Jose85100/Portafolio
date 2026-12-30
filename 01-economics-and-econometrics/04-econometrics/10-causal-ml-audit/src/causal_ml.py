"""Estimación AIPW y evaluación de políticas con predicciones fuera de muestra."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit


def _vector(x, name, n=None):
    a = np.asarray(x, dtype=float)
    if a.ndim != 1 or (n is not None and len(a) != n) or not np.isfinite(a).all():
        raise ValueError(f"{name}: vector finito de longitud compatible requerido")
    return a


def _inputs(y, d, e, m0, m1):
    y = _vector(y, "y")
    n = len(y)
    if n < 2:
        raise ValueError("Se requieren al menos dos observaciones")
    d, e, m0, m1 = [_vector(v, k, n) for v, k in
                    zip((d, e, m0, m1), ("d", "e", "m0", "m1"))]
    if not np.isin(d, [0, 1]).all() or not ((e > 0) & (e < 1)).all():
        raise ValueError("Tratamiento binario y propensiones estrictamente entre 0 y 1")
    return y, d, e, m0, m1


def summarize(scores, groups=None):
    """Error estándar por función de influencia, iid o agrupado por unidad."""
    s = _vector(scores, "scores")
    n = len(s)
    if n < 2:
        raise ValueError("Se requieren al menos dos puntuaciones")
    centered = s - s.mean()
    if groups is None:
        se = float(s.std(ddof=1) / np.sqrt(n))
    else:
        g = np.asarray(groups)
        if g.ndim != 1 or len(g) != n:
            raise ValueError("Grupos incompatibles")
        _, inv = np.unique(g, return_inverse=True)
        totals = np.bincount(inv, weights=centered)
        G = len(totals)
        if G < 2:
            raise ValueError("Se requieren al menos dos grupos")
        se = float(np.sqrt(G / (G - 1) * (totals @ totals)) / n)
    mean = float(s.mean())
    return {"estimate": mean, "se": se, "ci95": [mean - 1.96 * se, mean + 1.96 * se]}


def aipw(y, d, e, m0, m1, groups=None, overlap_threshold=0.05):
    y, d, e, m0, m1 = _inputs(y, d, e, m0, m1)
    if not 0 < overlap_threshold < 0.5:
        raise ValueError("Umbral de solapamiento inválido")
    scores = m1 - m0 + d * (y - m1) / e - (1 - d) * (y - m0) / (1 - e)
    result = summarize(scores, groups)
    weights = d / e + (1 - d) / (1 - e)
    result.update(n=len(y), extreme_share=float(np.mean((e < overlap_threshold) |
                                                       (e > 1 - overlap_threshold))),
                  weight_ess=float(weights.sum() ** 2 / (weights @ weights)),
                  propensity_range=[float(e.min()), float(e.max())])
    return result


def policy_value(y, d, e, m0, m1, policy, cost=0.0, groups=None):
    """Valor neto de una política binaria fija, con coste por tratamiento."""
    y, d, e, m0, m1 = _inputs(y, d, e, m0, m1)
    pi = _vector(policy, "policy", len(y))
    if not np.isin(pi, [0, 1]).all() or not np.isfinite(cost):
        raise ValueError("Política binaria y coste finito requeridos")
    mu = np.where(pi == 1, m1, m0)
    prob = np.where(pi == 1, e, 1 - e)
    scores = mu + (d == pi) * (y - mu) / prob - cost * pi
    return summarize(scores, groups)


def ridge_nuisance(x, d, y, x_test):
    """Modelos simples de referencia. Sustituibles por un estimador entrenado en cada fold."""
    a = np.column_stack([np.ones(len(x)), x])
    b = np.column_stack([np.ones(len(x_test)), x_test])
    penalty = np.eye(a.shape[1]) * 1e-3
    penalty[0, 0] = 0

    def loss(beta):
        z = a @ beta
        return np.logaddexp(0, z).sum() - d @ z + beta @ penalty @ beta / 2

    def grad(beta):
        return a.T @ (expit(a @ beta) - d) + penalty @ beta

    fit = minimize(loss, np.zeros(a.shape[1]), jac=grad, method="BFGS")
    if not fit.success and np.linalg.norm(grad(fit.x)) > 1e-4:
        raise RuntimeError(f"Falló el ajuste logístico: {fit.message}")
    predictions = [expit(b @ fit.x)]
    for arm in (0, 1):
        aa, yy = a[d == arm], y[d == arm]
        beta = np.linalg.solve(aa.T @ aa + penalty, aa.T @ yy)
        predictions.append(b @ beta)
    return tuple(predictions)


def crossfit(x, d, y, folds=5, seed=42, groups=None, nuisance=ridge_nuisance):
    """Separa entrenamiento y evaluación. Los grupos nunca cruzan folds."""
    x = np.asarray(x, dtype=float)
    d = _vector(d, "d")
    y = _vector(y, "y", len(d))
    n = len(d)
    if x.ndim != 2 or len(x) != n or not np.isfinite(x).all() or not np.isin(d, [0, 1]).all():
        raise ValueError("Covariables o tratamiento inválidos")
    if groups is None:
        inv = np.arange(n)
    else:
        g = np.asarray(groups)
        if g.ndim != 1 or len(g) != n:
            raise ValueError("Grupos incompatibles")
        _, inv = np.unique(g, return_inverse=True)
    units = np.unique(inv)
    if not 2 <= folds <= len(units):
        raise ValueError("Número de folds inválido")
    shuffled = np.random.default_rng(seed).permutation(units)
    out = np.empty((n, 3))
    fold_id = np.empty(n, dtype=int)
    for k, test_units in enumerate(np.array_split(shuffled, folds)):
        test = np.isin(inv, test_units)
        train = ~test
        if len(np.unique(d[train])) != 2:
            raise ValueError("Un fold de entrenamiento carece de un brazo")
        pred = np.asarray(nuisance(x[train], d[train], y[train], x[test]), dtype=float)
        if pred.shape != (3, int(test.sum())) or not np.isfinite(pred).all():
            raise ValueError("Predicciones auxiliares inválidas")
        out[test] = pred.T
        fold_id[test] = k
    if not ((out[:, 0] > 0) & (out[:, 0] < 1)).all():
        raise ValueError("Propensiones fuera del intervalo abierto (0,1)")
    return out[:, 0], out[:, 1], out[:, 2], fold_id

