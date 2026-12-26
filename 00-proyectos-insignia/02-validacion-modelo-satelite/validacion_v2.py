"""Segunda validación: somete la versión 2 del modelo de estrés a las pruebas que la primera no superó.

El validador reestima con su propio método (GLS iterado, frente a la máxima verosimilitud del desarrollador) y usa
criterios de aceptación escritos en `CRITERIOS`, iguales para ambas versiones.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import jarque_bera

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validacion as V  # noqa: E402
import estres_v2 as E2  # noqa: E402

CRITERIOS = {
    "rmse_vs_paseo": 1.0,  # el RMSE no debe superar al del paseo aleatorio
    "error_pico_max": 0.25,  # el pico fuera de tiempo no se desvía más de 25% del observado
    "signos_min": 0.90,  # proporción de cortes con todos los signos económicos esperados
    "vif_max": 5.0,
    "p_min": 0.05,
    "cobertura_90": (0.80, 1.0),  # cobertura empírica aceptable de la banda del 90%
}


def replicar(d: pd.DataFrame, m: E2.ModeloV2) -> pd.DataFrame:
    """Reestima con Cochrane-Orcutt iterado y compara con la máxima verosimilitud del desarrollador."""
    X = d[["tpm", "crec"]].shift(12).assign(covid=d["covid"]).loc[:m.fin].dropna()
    X.insert(0, "const", 1.0)
    r = sm.GLSAR(d["y"].loc[X.index], X, rho=1).iterative_fit(maxiter=50)
    val = pd.concat([r.params, pd.Series({"phi": float(r.model.rho[0])})])
    dev = pd.concat([m.params, pd.Series({"phi": m.phi})])
    ee = pd.Series(np.sqrt(np.diag(m.cov)), index=m.cov.index)
    return pd.DataFrame({"desarrollador": dev, "validador": val, "dif_en_errores_estandar": (val - dev) / ee})


def fuera_de_tiempo(d: pd.DataFrame, fin: str = "2022-06", h: int = 24) -> pd.DataFrame:
    """Añade la versión 2 a la prueba fuera de tiempo de la primera validación."""
    f = V.fuera_de_tiempo(d, fin, h)
    f["version_2"] = E2.proyectar(E2.ajustar(d, fin), d, h=h)
    return f


def backtest(d: pd.DataFrame, origenes: list[str], h: int = 12) -> pd.DataFrame:
    """Origen rodante de la versión 2: reestima en cada origen; guarda signos y banda del 90%."""
    filas = []
    for o in origenes:
        m = E2.ajustar(d, o)
        pr, bd = E2.proyectar(m, d, h=h), E2.bandas(m, d, h=h, n=2000)
        ok = bool((m.params[E2.REGRESORES] > 0).all())
        for k, (mes, v) in enumerate(pr.items(), start=1):
            filas.append({"origen": o, "modelo": "version_2", "h": k, "mes": mes, "pred": v, "obs": d["icv90"].loc[mes],
                          "p05": bd["p05"].loc[mes], "p95": bd["p95"].loc[mes], "signos_ok": ok})
    b = pd.DataFrame(filas)
    b["error_pb"] = 1e4 * (b["pred"] - b["obs"])
    b["dentro"] = b["obs"].between(b["p05"], b["p95"])
    return b


def diagnostico(d: pd.DataFrame, m: E2.ModeloV2) -> dict:
    e = m.innovaciones
    X = E2.diseno(d).loc[:m.fin].dropna()
    vif = {c: float(variance_inflation_factor(X.to_numpy(), i)) for i, c in enumerate(X.columns) if c != "const"}
    return {"ljung_box_p12": float(acorr_ljungbox(e, lags=[12])["lb_pvalue"].iloc[0]),
            "jarque_bera_p": float(jarque_bera(e)[1]), "arch_p": float(het_arch(e, nlags=6)[1]), "vif": vif}


def alternativas(d: pd.DataFrame, origenes: list[str], fin: str = "2022-06") -> pd.DataFrame:
    """Sensibilidad a la especificación: mismas dos variables con otros rezagos. Mide cuánto depende el resultado
    de haber elegido 12 meses."""
    filas = []
    original = E2.REZAGO
    try:
        for L in (6, 9, 12, 15, 18):
            E2.REZAGO = L
            err, signos = [], []
            for o in origenes:
                m = E2.ajustar(d, o)
                pr = E2.proyectar(m, d, h=12)
                signos.append(bool((m.params[E2.REGRESORES] > 0).all()))
                if len(pr) == 12:
                    err.append(1e4 * (pr.iloc[-1] - d["icv90"].loc[pr.index[-1]]))
            ot = E2.proyectar(E2.ajustar(d, fin), d, h=24)
            filas.append({"rezago": L, "rmse_12m_pb": float(np.sqrt(np.mean(np.square(err)))),
                          "rmse_fuera_de_tiempo_pb": float(1e4 * np.sqrt(((ot - d["icv90"].reindex(ot.index)) ** 2).mean())),
                          "signos_ok": float(np.mean(signos))})
    finally:
        E2.REZAGO = original
    return pd.DataFrame(filas).set_index("rezago")
