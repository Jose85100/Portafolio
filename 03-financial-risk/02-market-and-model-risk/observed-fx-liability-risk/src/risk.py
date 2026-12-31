"""Riesgo de incremento del costo en COP de un pasivo en USD."""
import csv
import math
from pathlib import Path
import numpy as np
from scipy.special import xlogy
from scipy.stats import chi2, norm


def losses(path):
    with Path(path).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    dates = [r["effective_from"] for r in rows]
    prices = np.array([float(r["cop_per_usd"]) for r in rows])
    if len(prices) < 3 or not np.isfinite(prices).all() or (prices <= 0).any() or dates != sorted(set(dates)):
        raise ValueError("Serie de TRM inválida")
    return dates[1:], prices[1:] / prices[:-1] - 1


def risk_estimates(sample, alpha=0.975, method="historical"):
    x = np.asarray(sample, dtype=float)
    if x.ndim != 1 or len(x) < 2 or not np.isfinite(x).all() or not 0 < alpha < 1:
        raise ValueError("Muestra o nivel inválido")
    if method == "historical":
        q = float(np.sort(x)[math.ceil(alpha * len(x)) - 1])
        # Integral de cuantiles de la distribución empírica, incluidos átomos.
        es = q + float(np.maximum(x - q, 0).mean()) / (1 - alpha)
    elif method == "normal":
        mu, sigma = float(x.mean()), float(x.std(ddof=1))
        q = mu + sigma * norm.ppf(alpha)
        es = mu + sigma * norm.pdf(norm.ppf(alpha)) / (1 - alpha)
    else:
        raise ValueError("Método desconocido")
    return float(q), float(es)


def liability_risk(sample, spot, usd, hedge_fraction=0.0, forward_rate=None, alpha=0.975):
    """VaR y ES en COP del costo incremental de un pasivo con forward hipotético."""
    if forward_rate is None:
        if hedge_fraction != 0:
            raise ValueError("Una cobertura requiere una tasa forward explícita")
        forward_rate = spot
    if not all(math.isfinite(v) for v in (spot, usd, hedge_fraction, forward_rate)):
        raise ValueError("Parámetros finitos requeridos")
    if spot <= 0 or usd <= 0 or forward_rate <= 0 or not 0 <= hedge_fraction <= 1:
        raise ValueError("Exposición, tasas o cobertura inválidas")
    x = np.asarray(sample, dtype=float)
    incremental = usd * ((1 - hedge_fraction) * spot * x + hedge_fraction * (forward_rate - spot))
    q, es = risk_estimates(incremental, alpha, "historical")
    return {"var_cop": q, "es_cop": es}


def kupiec(breaches, n, alpha):
    if n < 1 or not 0 <= breaches <= n or not 0 < alpha < 1:
        raise ValueError("Conteos o nivel inválidos")
    p, observed = 1 - alpha, breaches / n
    null = xlogy(breaches, p) + xlogy(n - breaches, 1 - p)
    fitted = xlogy(breaches, observed) + xlogy(n - breaches, 1 - observed)
    lr = max(0.0, float(2 * (fitted - null)))
    return {"lr_uc": lr, "p_value": float(chi2.sf(lr, 1))}


def independence(breaches):
    """Contraste de independencia de primer orden sobre excedencias consecutivas."""
    b = np.asarray(breaches)
    if b.ndim != 1 or len(b) < 2 or not np.isin(b, [0, 1]).all():
        raise ValueError("Se requieren al menos dos indicadores binarios")
    counts = np.zeros((2, 2), dtype=int)
    for previous, current in zip(b[:-1].astype(int), b[1:].astype(int)):
        counts[previous, current] += 1

    def loglik(k, n, p):
        return float(xlogy(k, p) + xlogy(n - k, 1 - p))

    total = int(counts.sum())
    p = float(counts[:, 1].sum() / total)
    null = loglik(int(counts[:, 1].sum()), total, p)
    alternative = 0.0
    for row in counts:
        n = int(row.sum())
        if n:
            alternative += loglik(int(row[1]), n, float(row[1] / n))
    lr = max(0.0, 2 * (alternative - null))
    return {"lr_ind": lr, "p_ind": float(chi2.sf(lr, 1)), "transitions": counts.tolist()}


def backtest(dates, x, *, start="2022-01-01", window=250, alpha=0.975):
    x = np.asarray(x, dtype=float)
    if (x.ndim != 1 or not np.isfinite(x).all() or len(dates) != len(x)
            or dates != sorted(set(dates)) or isinstance(window, bool)
            or not isinstance(window, int) or window < 2 or not 0 < alpha < 1):
        raise ValueError("Fechas o ventana inválidas")
    results = []
    for t in range(window, len(x)):
        if dates[t] < start:
            continue
        for method in ("historical", "normal"):
            q, es = risk_estimates(x[t-window:t], alpha, method)
            loss = float(x[t])
            pinball = (alpha - float(loss < q)) * (loss - q)
            results.append(dict(date=dates[t], method=method, loss=loss, var=q, es=es,
                                breach=int(loss > q), pinball=pinball))
    return results


def summarize(results, alpha=0.975):
    summary = {}
    for method in ("historical", "normal"):
        rows = sorted((r for r in results if r["method"] == method), key=lambda r: r["date"])
        if len(rows) < 2 or len({r["date"] for r in rows}) != len(rows):
            raise ValueError("Evaluación vacía")
        count = sum(r["breach"] for r in rows)
        uc = kupiec(count, len(rows), alpha)
        ind = independence([r["breach"] for r in rows])
        lr_cc = uc["lr_uc"] + ind["lr_ind"]
        summary[method] = {"n": len(rows), "breaches": count, "rate": count / len(rows),
                           "mean_pinball": float(np.mean([r["pinball"] for r in rows])),
                           **uc, **ind, "lr_cc": lr_cc, "p_cc": float(chi2.sf(lr_cc, 2))}
    return summary
