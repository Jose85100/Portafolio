"""Del modelo a la decisión: scorecard en puntos y corte por valor esperado sobre tarjetas UCI 350 (Taiwán, 2005).

El caso es de seguimiento de cuentas existentes: se decide a qué clientes intervenir antes del próximo pago. El corte se
elige en una muestra de validación y se evalúa una sola vez en la muestra de prueba, que es la misma del benchmark vecino.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split

DATOS = Path(__file__).resolve().parents[1] / "data" / "default-of-credit-card-clients.xls"
SHA256 = "30c6be3abd8dcfd3e6096c828bad8c2f011238620f5369220bd60cfc82700933"
META = "default payment next month"
VARIABLES = {"LIMIT_BAL": "Cupo", "PAY_0": "Estado de pago, septiembre", "PAY_2": "Estado de pago, agosto",
             "PAY_3": "Estado de pago, julio", "PAY_4": "Estado de pago, junio"}
# Estados de pago: -2 sin consumo, -1 pagó todo, 0 usa rotativo, 1 o más = meses de atraso.
CORTES_PAGO = [-np.inf, -1, 0, 1, np.inf]
ETIQUETAS_PAGO = ["Sin consumo o pagó todo", "Usa rotativo", "Atraso de 1 mes", "Atraso de 2 meses o más"]


def cargar() -> pd.DataFrame:
    if hashlib.sha256(DATOS.read_bytes()).hexdigest() != SHA256:
        raise ValueError("el archivo no coincide con la fuente registrada")
    df = pd.read_excel(DATOS, header=1)
    # Saldo facturado del último mes como aproximación de la exposición; los saldos a favor cuentan como cero.
    return df.assign(exposicion=df["BILL_AMT1"].clip(lower=0))


def particiones(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Desarrollo 50%, validación 25% y prueba 25%. La prueba coincide con la del benchmark (semilla 42)."""
    resto, prueba = train_test_split(df, test_size=0.25, random_state=42, stratify=df[META])
    desarrollo, validacion = train_test_split(resto, test_size=1 / 3, random_state=42, stratify=resto[META])
    return desarrollo, validacion, prueba


# ---------------------------------------------------------------- scorecard
@dataclass
class Scorecard:
    cortes: dict
    woe: dict
    modelo: LogisticRegression
    puntos_base: float = 600.0  # puntaje cuando hay `momios_base` pagadores por cada impago
    momios_base: float = 20.0
    pdo: float = 20.0  # puntos que duplican los momios

    @property
    def factor(self) -> float:
        return self.pdo / np.log(2)

    def _bins(self, d: pd.DataFrame, v: str) -> np.ndarray:
        return pd.cut(d[v], self.cortes[v], labels=False).to_numpy(dtype=int)

    def transformar(self, d: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame({v: self.woe[v][self._bins(d, v)] for v in VARIABLES}, index=d.index)

    def pd_(self, d: pd.DataFrame) -> np.ndarray:
        return self.modelo.predict_proba(self.transformar(d))[:, 1]

    def tabla_puntos(self) -> pd.DataFrame:
        """Puntos por atributo. La constante se reparte por igual entre variables y los puntos se redondean."""
        n = len(VARIABLES)
        offset = self.puntos_base - self.factor * np.log(self.momios_base)
        a = float(self.modelo.intercept_[0])
        filas = []
        for (v, nombre), b in zip(VARIABLES.items(), self.modelo.coef_[0]):
            c = self.cortes[v]
            for i, w in enumerate(self.woe[v]):
                if v == "LIMIT_BAL":
                    et = f"Hasta {c[i + 1]:,.0f}" if i == 0 else (f"Más de {c[i]:,.0f}" if i == len(c) - 2 else f"{c[i]:,.0f} a {c[i + 1]:,.0f}")
                else:
                    et = ETIQUETAS_PAGO[i]
                filas.append({"variable": nombre, "columna": v, "bin": i, "atributo": et, "woe": w,
                              "puntos": int(round(offset / n - self.factor * (a / n + b * w)))})
        return pd.DataFrame(filas)

    def puntaje(self, d: pd.DataFrame) -> np.ndarray:
        t = self.tabla_puntos().set_index(["columna", "bin"])["puntos"]
        return sum(t.loc[v].to_numpy()[self._bins(d, v)] for v in VARIABLES)


def ajustar(desarrollo: pd.DataFrame) -> Scorecard:
    cortes, woe = {}, {}
    for v in VARIABLES:
        if v == "LIMIT_BAL":
            c = desarrollo[v].quantile([0, .2, .4, .6, .8, 1]).to_numpy(dtype=float)
            c[0], c[-1] = -np.inf, np.inf
        else:
            c = np.array(CORTES_PAGO, dtype=float)
        g = desarrollo[META].groupby(pd.cut(desarrollo[v], c, labels=False)).agg(["count", "sum"]).reindex(range(len(c) - 1), fill_value=0)
        malos, buenos = g["sum"].to_numpy(), (g["count"] - g["sum"]).to_numpy()
        k = len(malos)
        cortes[v], woe[v] = c, np.log((buenos + .5) / (buenos.sum() + .5 * k)) - np.log((malos + .5) / (malos.sum() + .5 * k))
    sc = Scorecard(cortes, woe, LogisticRegression(max_iter=1000))
    sc.modelo.fit(sc.transformar(desarrollo), desarrollo[META])
    return sc


def metricas(y: np.ndarray, p: np.ndarray) -> dict:
    fpr, tpr, _ = roc_curve(y, p)
    auc = roc_auc_score(y, p)
    return {"auc": float(auc), "gini": float(2 * auc - 1), "ks": float((tpr - fpr).max()),
            "pd_media": float(np.mean(p)), "tasa_observada": float(np.mean(y))}


# ---------------------------------------------------------------- decisión
@dataclass(frozen=True)
class Supuestos:
    """Supuestos de negocio, no estimados con estos datos. Montos en dólares de Taiwán (NT$)."""
    lgd: float = 0.75  # pérdida dado el impago, la misma supuesta para tarjeta en los proyectos insignia
    efectividad: float = 0.20  # fracción de la pérdida que evita intervenir a tiempo
    costo: float = 1500.0  # gestión y margen perdido por cliente intervenido


def valor(d: pd.DataFrame, intervenir: np.ndarray, s: Supuestos) -> np.ndarray:
    """Valor neto por cliente con el impago observado: pérdida evitada menos costo de intervenir."""
    evitada = d[META].to_numpy() * s.lgd * d["exposicion"].to_numpy() * s.efectividad
    return np.where(intervenir, evitada - s.costo, 0.0)


def curva_corte(d: pd.DataFrame, puntaje: np.ndarray, s: Supuestos) -> pd.DataFrame:
    """Valor de intervenir a todos los clientes con puntaje menor o igual a cada corte posible."""
    filas = []
    for c in np.unique(puntaje):
        x = puntaje <= c
        filas.append({"corte": int(c), "intervenidos": float(x.mean()), "valor_por_cliente": float(valor(d, x, s).mean())})
    return pd.DataFrame(filas)


def corte_optimo(d: pd.DataFrame, puntaje: np.ndarray, s: Supuestos) -> int | None:
    """Corte de mayor valor en la muestra dada; None si ninguno supera a no intervenir."""
    c = curva_corte(d, puntaje, s)
    i = c["valor_por_cliente"].idxmax()
    return int(c.loc[i, "corte"]) if c.loc[i, "valor_por_cliente"] > 0 else None


def politicas(d: pd.DataFrame, puntaje: np.ndarray, p: np.ndarray, corte: int | None, s: Supuestos) -> dict[str, np.ndarray]:
    return {"No intervenir": np.zeros(len(d), bool), "Intervenir a todos": np.ones(len(d), bool),
            "Corte de puntaje": puntaje <= (-np.inf if corte is None else corte),
            "Pérdida esperada": p * s.lgd * d["exposicion"].to_numpy() * s.efectividad > s.costo}


def evaluar(d: pd.DataFrame, pol: dict[str, np.ndarray], s: Supuestos, n: int = 2000, semilla: int = 20261224) -> pd.DataFrame:
    """Valor de cada política con intervalo bootstrap del 95% por clientes (remuestreo común a todas)."""
    rng = np.random.default_rng(semilla)
    V = np.column_stack([valor(d, x, s) for x in pol.values()])
    malos = d[META].to_numpy() == 1
    B = np.array([V[rng.integers(0, len(V), len(V))].mean(axis=0) for _ in range(n)])
    lo, hi = np.quantile(B, [.025, .975], axis=0)
    t = pd.DataFrame({"intervenidos": [x.mean() for x in pol.values()], "impagos_captados": [x[malos].mean() for x in pol.values()],
                      "valor_por_cliente": V.mean(axis=0), "ic_bajo": lo, "ic_alto": hi}, index=list(pol))
    nombres = list(pol)
    dif = B[:, nombres.index("Pérdida esperada")] - B[:, nombres.index("Corte de puntaje")]
    t.attrs["dif_perdida_vs_corte"] = tuple(float(x) for x in np.quantile(dif, [.025, .5, .975]))
    return t


def sensibilidad(val: pd.DataFrame, pru: pd.DataFrame, sc: Scorecard, efectividades=(.1, .2, .3), costos=(750., 1500., 3000.)) -> pd.DataFrame:
    """Vuelve a elegir el corte en validación para cada combinación de supuestos y mide el valor en prueba."""
    filas = []
    sv, sp, pp = sc.puntaje(val), sc.puntaje(pru), sc.pd_(pru)
    for e in efectividades:
        for c in costos:
            s = Supuestos(efectividad=e, costo=c)
            k = corte_optimo(val, sv, s)
            pol = politicas(pru, sp, pp, k, s)
            filas.append({"efectividad": e, "costo": c, "corte": k, **{f"valor_{n}": float(valor(pru, pol[n], s).mean())
                          for n in ("Intervenir a todos", "Corte de puntaje", "Pérdida esperada")}})
    return pd.DataFrame(filas)


def por_grupo(d: pd.DataFrame, intervenir: np.ndarray, p: np.ndarray) -> pd.DataFrame:
    """Resultados por sexo y edad. Ninguna de las dos entra al modelo; se usan solo para revisar la decisión."""
    edad = pd.cut(d["AGE"], [0, 29, 39, 49, 120], labels=["Hasta 29", "30 a 39", "40 a 49", "50 o más"])
    sexo = d["SEX"].map({1: "Hombres", 2: "Mujeres"})
    x = pd.DataFrame({"y": d[META].to_numpy(), "x": intervenir, "p": p})
    filas = []
    for dim, g in (("Sexo", sexo.to_numpy()), ("Edad", np.asarray(edad.astype(str)))):
        for nombre in sorted(set(g)):
            z = x[g == nombre]
            filas.append({"dimensión": dim, "grupo": nombre, "n": len(z), "pd_media": z.p.mean(), "impago_observado": z.y.mean(),
                          "intervenidos": z.x.mean(), "impagos_captados": z.loc[z.y == 1, "x"].mean(),
                          "intervenidos_sin_impago": z.loc[z.y == 0, "x"].mean()})
    return pd.DataFrame(filas)
