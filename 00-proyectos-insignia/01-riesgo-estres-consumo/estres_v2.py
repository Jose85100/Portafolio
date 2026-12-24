"""Segunda versión del modelo de estrés de consumo: responde a los hallazgos de la validación (proyecto 02).

Cambios frente a `estres.py`, que se conserva sin modificar como versión de referencia:

- La persistencia pasa de la variable dependiente al error: regresión de niveles con errores AR(1) (H1, H2, H5).
- Dos regresores, TPM y crecimiento del crédito, ambos con rezago fijo de 12 meses. Sin búsqueda de rezagos (H3)
  y sin inflación, que es colineal con la TPM (H4).
- El severo repite el ciclo observado desde 2021 sobre las condiciones de hoy (H6) y el horizonte sube a 36 meses,
  porque con 12 meses de rezago un horizonte de 24 solo dejaba ver el primer año del choque.
- Las proyecciones llevan bandas de incertidumbre y la pérdida se reporta como rango de LGD (H7).
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.statespace.sarimax import SARIMAX

sys.path.insert(0, str(Path(__file__).resolve().parent))
import estres as E  # noqa: E402
from comun import expit, logit  # noqa: E402

REGRESORES = ["tpm", "crec"]
REZAGO = 12
HORIZONTE = 36
INTENSIDAD = {"Base": 0.0, "Adverso": 0.5, "Severo": 1.0}


def diseno(d: pd.DataFrame) -> pd.DataFrame:
    """Matriz de regresores: macro rezagada 12 meses e indicadora de alivios."""
    X = d[REGRESORES].shift(REZAGO).assign(covid=d["covid"])
    return sm.add_constant(X, has_constant="add")


@dataclass
class ModeloV2:
    params: pd.Series  # coeficientes de la relación de niveles
    phi: float  # persistencia del error
    sigma: float  # desviación estándar de la innovación mensual
    cov: pd.DataFrame  # covarianza de (coeficientes, phi)
    residuos: pd.Series  # u_t = y_t - X_t b
    innovaciones: pd.Series  # u_t - phi u_{t-1}
    fin: str


def ajustar(d: pd.DataFrame, fin: str | None = None) -> ModeloV2:
    """Máxima verosimilitud exacta de la regresión con errores AR(1)."""
    dd = d.loc[:fin]
    X = diseno(dd).dropna()
    y = dd["y"].reindex(X.index).dropna()
    X = X.loc[y.index]
    r = SARIMAX(y.to_numpy(), exog=X.to_numpy(), order=(1, 0, 0)).fit(disp=0, method="powell", maxiter=2000)
    if not r.mle_retvals["converged"]:
        raise RuntimeError(f"la estimación con datos hasta {y.index[-1]} no convergió")
    nombres = list(X.columns)
    b = pd.Series(r.params[:len(nombres)], index=nombres)
    phi = float(r.params[len(nombres)])
    u = y - X @ b
    k = len(nombres) + 1
    cov = pd.DataFrame(np.asarray(r.cov_params())[:k, :k], index=nombres + ["phi"], columns=nombres + ["phi"])
    return ModeloV2(b, phi, float(np.sqrt(r.params[-1])), cov, u, (u - phi * u.shift(1)).dropna(), y.index[-1])


def proyectar(m: ModeloV2, d: pd.DataFrame, futuro: pd.DataFrame | None = None, h: int = HORIZONTE) -> pd.Series:
    """Pronóstico desde m.fin. Sin `futuro` usa la macro observada después del corte (pronóstico condicional)."""
    X = _diseno_futuro(m, d, futuro, h)
    decae = m.phi ** np.arange(1, len(X) + 1)
    return expit(X @ m.params + decae * m.residuos.iloc[-1]).rename("icv90")


def _diseno_futuro(m: ModeloV2, d: pd.DataFrame, futuro: pd.DataFrame | None, h: int) -> pd.DataFrame:
    cols = REGRESORES + ["covid"]
    todo = d[cols] if futuro is None else pd.concat([d.loc[:m.fin, cols], futuro[cols]])
    i0 = todo.index.get_loc(m.fin)
    return diseno(todo).iloc[i0 + 1:i0 + 1 + h]


def bandas(m: ModeloV2, d: pd.DataFrame, futuro: pd.DataFrame | None = None, h: int = HORIZONTE,
           n: int = 5000, semilla: int = 20261224, cuantiles=(0.05, 0.5, 0.95)) -> pd.DataFrame:
    """Bandas por simulación: incertidumbre de parámetros (normal asintótica) y de las innovaciones (remuestreo).
    Son condicionales a la trayectoria macro; no incluyen el error de pronosticar la propia macro."""
    rng = np.random.default_rng(semilla)
    X = _diseno_futuro(m, d, futuro, h)
    centro = np.append(m.params.to_numpy(), m.phi)
    th = rng.multivariate_normal(centro, m.cov.to_numpy(), size=n)
    b, phi = th[:, :-1], np.clip(th[:, -1], 0, 0.995)
    x_fin = diseno(d).loc[m.fin].to_numpy()
    u = d["y"].loc[m.fin] - b @ x_fin
    inn = m.innovaciones.to_numpy()
    eps = rng.choice(inn - inn.mean(), size=(n, len(X)))
    sim = np.empty((n, len(X)))
    for j in range(len(X)):
        u = phi * u + eps[:, j]
        sim[:, j] = b @ X.iloc[j].to_numpy() + u
    q = np.quantile(expit(sim), cuantiles, axis=0)
    return pd.DataFrame(q.T, index=X.index, columns=[f"p{int(100 * c):02d}" for c in cuantiles])


# ---------------------------------------------------------------- escenarios
def inicio_ciclo(d: pd.DataFrame) -> str:
    """Último mes con la TPM en su mínimo de la muestra: el punto de partida del ciclo de alzas de 2021."""
    t = d["tpm"]
    return t.index[np.isclose(t, t.min())][-1]


def escenarios(d: pd.DataFrame, h: int = HORIZONTE) -> dict[str, pd.DataFrame]:
    """Repite los cambios observados de TPM y crédito desde el inicio del último ciclo sobre el nivel de hoy.

    Base: condiciones constantes. Adverso: la mitad del ciclo. Severo: el ciclo completo. Tasa y crédito se mueven
    juntos como lo hicieron en la historia, en vez de recibir choques independientes."""
    ultimo = d["icv90"].last_valid_index()
    i0 = d.index.get_loc(inicio_ciclo(d))
    ciclo = d[REGRESORES].iloc[i0 + 1:i0 + 1 + h].to_numpy() - d[REGRESORES].iloc[i0].to_numpy()
    if len(ciclo) < h:
        raise ValueError("la historia posterior al inicio del ciclo es más corta que el horizonte")
    futuro = pd.period_range(pd.Period(ultimo, "M") + 1, periods=h, freq="M").astype(str)
    hoy = d.loc[ultimo, REGRESORES].to_numpy(dtype=float)
    return {k: pd.DataFrame(hoy + a * ciclo, index=futuro, columns=REGRESORES).assign(covid=0)
            for k, a in INTENSIDAD.items()}


def estres_inverso(m: ModeloV2, d: pd.DataFrame, umbral: float, h: int = HORIZONTE) -> float:
    """Fracción del ciclo 2021 que lleva el pico proyectado hasta `umbral`. NaN si ni el doble del ciclo alcanza."""
    esc = escenarios(d, h)
    base, severo = esc["Base"], esc["Severo"]

    def pico(a: float) -> float:
        f = base.copy()
        f[REGRESORES] = base[REGRESORES] + a * (severo[REGRESORES] - base[REGRESORES])
        return float(proyectar(m, d, f, h).max())

    lo, hi = 0.0, 2.0
    if pico(lo) >= umbral:
        return 0.0
    if pico(hi) < umbral:
        return float("nan")
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if pico(mid) < umbral else (lo, mid)
    return hi


# ---------------------------------------------------------------- pérdida y apetito
def rango_perdida(imp: pd.DataFrame, choque: float = 0.15) -> pd.DataFrame:
    """Pérdida incremental por escenario, en billones, con la LGD supuesta y con ±15 pp."""
    filas = {}
    for nombre, ch in (("LGD baja", -choque), ("LGD central", 0.0), ("LGD alta", choque)):
        alza = (imp["icv90_pico"] - imp["icv90_actual"]).clip(lower=0)
        filas[nombre] = (alza * imp["saldo"] * (imp["lgd"] + ch).clip(0.05, 1.0)).groupby(imp["escenario"]).sum() / 1e12
    return pd.DataFrame(filas).reindex(list(INTENSIDAD))


def marco_apetito(p: pd.DataFrame, imp: pd.DataFrame, betas: pd.DataFrame, r2_min: float = 0.5) -> pd.DataFrame:
    """Límites por producto. Apetito y tolerancia son los percentiles 75 y 90 de la historia, como en la primera versión;
    la capacidad es el pico severo recalibrado. Añade el pico base, para ver qué límites se cruzarían sin choque, y
    marca como indicativa la capacidad de los productos que siguen poco al sistema."""
    t = E.marco_apetito(p, imp)
    base = imp[imp["escenario"] == "Base"].set_index("producto")["icv90_pico"]
    t.insert(1, "pico_base", base.reindex(t.index))
    t["estado_en_base"] = np.where(t["pico_base"] <= t["apetito_p75"], "Verde",
                                   np.where(t["pico_base"] <= t["tolerancia_p90"], "Ámbar", "Rojo"))
    t["capacidad"] = np.where(betas["r2"].reindex(t.index) >= r2_min, "Utilizable", "Indicativa")
    return t
