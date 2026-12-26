"""Genera y ejecuta notebook_v2.ipynb del proyecto 02 (segunda validación, sobre la versión 2 del modelo)."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import construir_notebook  # noqa: E402

C = []
md = lambda s: C.append(("md", s))  # noqa: E731
code = lambda s: C.append(("code", s))  # noqa: E731

md("""# Segunda validación: ¿la versión 2 del modelo de estrés ya puede usarse?

**Objeto.** La [versión 2](../01-riesgo-estres-consumo/notebook_v2.ipynb), con la que el desarrollador responde al
[primer dictamen](notebook.ipynb). La condición de reapertura era adoptar el modelo remediado, recalibrar el severo y repetir el
backtest.

**Método.** Se repiten las pruebas que la primera versión no superó, con los mismos cortes y orígenes, y se buscan problemas
nuevos que el cambio haya introducido. El dictamen sale de una regla: con un hallazgo alto abierto no se aprueba.""")
code("""import sys, warnings, json
from pathlib import Path
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path.cwd())); sys.path.insert(0, str(Path.cwd().parent))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
import validacion as V
import validacion_v2 as W
E, E2, K = V.E, W.E2, W.CRITERIOS
pd.set_option("display.float_format", lambda v: f"{v:,.4f}"); pd.set_option("display.max_colwidth", 220)
FIG = Path("figuras"); s = E.series_consumo(); p = E.por_producto(); d = E.base_modelo(s); m = E2.ajustar(d)
SEG, NUEVOS = [], []
def seguimiento(id_, estado, evidencia):
    SEG.append({"id": id_, "estado": estado, "evidencia": evidencia})
def nuevo(id_, area, severidad, evidencia, condicion):
    NUEVOS.append({"id": id_, "área": area, "severidad": severidad, "evidencia": evidencia, "condición": condicion})
K""")
md("## 1. Replicación con otro estimador")
code("""rep = W.replicar(d, m)
print(f"Diferencia máxima: {rep.dif_en_errores_estandar.abs().max():.2f} errores estándar")
assert rep.dif_en_errores_estandar.abs().max() < 1
rep""")
md("## 2. Fuera de tiempo: la prueba que la primera versión perdió")
code("""f = W.fuera_de_tiempo(d)
rmse = {c: float(1e4 * np.sqrt(((f[c] - f.observado) ** 2).mean())) for c in ["desarrollador", "version_2", "paseo_aleatorio"]}
b22 = E2.bandas(E2.ajustar(d, "2022-06"), d, h=24)
sesgo = f.version_2.max() / f.observado.max() - 1
print("RMSE 24 meses (pb):", {k: round(v) for k, v in rmse.items()})
print(f"Pico: observado {f.observado.max():.2%}, versión 1 {f.desarrollador.max():.2%}, versión 2 {f.version_2.max():.2%} ({sesgo:+.0%})")
fig, ax = plt.subplots(figsize=(10, 4.2))
obs = 100 * d.icv90.loc["2021-01":"2024-06"]; pos = {x: i for i, x in enumerate(obs.index)}; xs = [pos[x] for x in f.index]
ax.plot(range(len(obs)), obs, color="k", lw=2, label="Observado")
ax.plot(xs, 100 * f.desarrollador, color="tab:red", ls="--", label="Versión 1")
ax.plot(xs, 100 * f.version_2, color="tab:blue", label="Versión 2")
ax.fill_between(xs, 100 * b22.p05, 100 * b22.p95, color="tab:blue", alpha=.12, label="Banda 90%, versión 2")
ax.set_xticks(range(0, len(obs), 6)); ax.set_xticklabels(obs.index[::6]); ax.grid(alpha=.3); ax.legend(loc="upper left")
ax.set_title("ICV 90+ (%): pronóstico condicional con datos hasta 2022-06")
plt.tight_layout(); plt.savefig(FIG / "fuera_de_tiempo_v2.png", dpi=130); plt.show()
ok1 = rmse["version_2"] <= K["rmse_vs_paseo"] * rmse["paseo_aleatorio"] and abs(sesgo) <= K["error_pico_max"]
seguimiento("H1", "Cerrado" if ok1 else "Abierto", f"RMSE {rmse['version_2']:.0f} pb frente a {rmse['desarrollador']:.0f} de la versión 1 y {rmse['paseo_aleatorio']:.0f} del paseo aleatorio.")
if sesgo < -0.10:
    nuevo("N1", "Desempeño", "Media", f"El pronóstico central queda {abs(sesgo):.0%} por debajo del pico observado ({f.version_2.max():.2%} frente a {f.observado.max():.2%}).",
          "Fijar límites mirando también el percentil 95 de la banda, no solo la trayectoria central.")""")
md("""**Lectura.** El error cambió de lado. La versión 1 casi duplicaba el pico; la 2 acompaña la subida pero se queda corta. En un
modelo de estrés quedarse corto importa, así que se registra como hallazgo nuevo aunque pase el criterio.""")

md("## 3. Backtest de origen rodante")
code("""orig = [str(x) for x in pd.period_range("2020-06", "2025-08", freq="3M")]
b2 = W.backtest(d, orig); b1 = V.backtest_rodante(d, orig, 12)
b = pd.concat([b1, b2])
tab = b.groupby(["modelo", "h"]).error_pb.apply(lambda e: np.sqrt((e ** 2).mean())).unstack()[[1, 3, 6, 12]]
tab.loc[["version_2", "desarrollador", "paseo_aleatorio"]].round(1)""")
code("""x = b[b.h == 12].pivot(index="origen", columns="modelo", values="error_pb").dropna()
dm = V.diebold_mariano(x.version_2.values, x.paseo_aleatorio.values, 12)
cob = float(b2.dentro.mean())
print(f"Diebold-Mariano a 12 meses contra el paseo aleatorio: {dm[0]:.2f} (p = {dm[1]:.3f}), {len(x)} orígenes solapados")
print(f"Cobertura empírica de la banda del 90%: {cob:.0%}")
ok2 = tab.loc["version_2", 12] <= K["rmse_vs_paseo"] * tab.loc["paseo_aleatorio", 12]
seguimiento("H2", "Cerrado" if ok2 else "Abierto", f"A 12 meses, {tab.loc['version_2', 12]:.0f} pb frente a {tab.loc['desarrollador', 12]:.0f} de la versión 1 y {tab.loc['paseo_aleatorio', 12]:.0f} del paseo aleatorio.")
if not K["cobertura_90"][0] <= cob <= K["cobertura_90"][1]:
    nuevo("N0", "Incertidumbre", "Alta", f"La banda del 90% cubre {cob:.0%}.", "Recalibrar las bandas.")""")

md("## 4. Estabilidad y dependencia del rezago")
code("""signos = float(b2.groupby("origen").signos_ok.first().mean())
seguimiento("H3", "Cerrado" if signos >= K["signos_min"] else "Abierto", f"Signos económicos esperados en {signos:.0%} de los {len(orig)} orígenes, con una especificación única.")
alt = W.alternativas(d, orig)
print(f"Signos correctos en {signos:.0%} de los orígenes")
alt.round(2)""")
code("""malos = alt.index[alt.signos_ok < K["signos_min"]].tolist()
nuevo("N2", "Solidez conceptual", "Media",
      f"El resultado depende del rezago: con {' y '.join(str(x) for x in malos)} meses los signos no se sostienen. Los 12 meses se fijaron conociendo "
      "el ciclo 2022-2024, así que las pruebas históricas no son del todo ciegas.",
      "Congelar la especificación y seguir su error con los datos que publique la SFC desde septiembre de 2026.")""")

md("## 5. Diagnóstico estadístico")
code("""dg = W.diagnostico(d, m)
from statsmodels.stats.diagnostic import acorr_ljungbox
fuera = m.innovaciones[(m.innovaciones.index < "2020-04") | (m.innovaciones.index > "2021-03")]
lb_fuera = float(acorr_ljungbox(fuera, lags=[12])["lb_pvalue"].iloc[0])
vif = max(dg["vif"].values())
print({k: v for k, v in dg.items() if k != "vif"}, "| VIF máximo:", round(vif, 2))
print("Innovaciones más grandes:", m.innovaciones.abs().nlargest(5).round(2).to_dict())
print(f"Ljung-Box (12) sin el periodo de alivios: p = {lb_fuera:.4f}")
seguimiento("H4", "Cerrado" if vif <= K["vif_max"] else "Abierto", f"VIF máximo {vif:.1f}, frente a 12,1 en la versión 1.")
limpio = min(dg["ljung_box_p12"], dg["jarque_bera_p"], dg["arch_p"]) >= K["p_min"]
seguimiento("H5", "Cerrado" if limpio else "Abierto", f"Innovaciones aún autocorrelacionadas y no normales (Ljung-Box p = {dg['ljung_box_p12']:.1e}); las mayores están en el periodo de alivios de 2020.")""")
md("""**Lectura.** H5 no se cierra. Los alivios de 2020 dejan saltos que una variable indicadora no absorbe. Por eso las bandas
remuestrean las innovaciones observadas en vez de suponer normalidad, y su cobertura se comprobó en la sección 3.""")

md("## 6. Escenarios y supuestos")
code("""esc = E2.escenarios(d); proy = {k: E2.proyectar(m, d, v) for k, v in esc.items()}
sev = V.severidad_relativa(proy, d); print(sev)
seguimiento("H6", "Cerrado" if sev.loc["Severo", "supera_historia"] else "Abierto", f"Pico severo de {sev.loc['Severo', 'pico']:.2%} frente al máximo observado de {sev.maximo_historico.iloc[0]:.2%}.")
tmax, hmax = esc["Severo"].tpm.max(), d.tpm.max()
if tmax > hmax:
    nuevo("N3", "Escenarios", "Media", f"El severo lleva la TPM a {tmax:.1f}%, por encima del máximo de la muestra ({hmax:.2f}%): el modelo extrapola.",
          "Presentar el severo junto con el estrés inverso y no usarlo como pronóstico.")
betas = E.sensibilidades_producto(p, s); imp = E.impacto_perdida(proy, s, p, betas); rango = E2.rango_perdida(imp)
seguimiento("H7", "Mitigado", f"La pérdida severa se reporta como rango ({rango.loc['Severo', 'LGD baja']:.1f} a {rango.loc['Severo', 'LGD alta']:.1f} billones); las LGD siguen siendo supuestas.")
seguimiento("H8", "Mitigado", f"La capacidad de rotativo se marca como indicativa (R² {betas.r2['Rotativo']:.2f}).")""")

md("## 7. Segundo dictamen")
code("""H = pd.read_csv("resultados/hallazgos.csv")[["id", "área", "severidad"]]
S = pd.DataFrame(SEG).merge(H, on="id")[["id", "área", "severidad", "estado", "evidencia"]]
N = pd.DataFrame(NUEVOS)
altas = int(((S.severidad == "Alta") & (S.estado == "Abierto")).sum() + (N.severidad == "Alta").sum())
dictamen = ("No aprobado" if altas else
            "Aprobado con condiciones para escenarios de estrés y límites de apetito; no apto para provisiones ni capital regulatorio")
print(f"Altos abiertos: {altas}. Seguimiento: {S.estado.value_counts().to_dict()}. Nuevos: {len(N)}.")
print("Dictamen:", dictamen)
S""")
code("""N""")
md("""**Alcance del dictamen.** Autoriza usar el modelo para dimensionar escenarios y proponer límites sobre datos agregados, con las
condiciones de la tabla. Desarrollo y validación los hizo el mismo autor con código y estimadores separados; en una entidad, la
validación debe hacerla un equipo independiente.""")
code("""S.to_csv("resultados/seguimiento_hallazgos_v2.csv", index=False)
N.to_csv("resultados/hallazgos_v2.csv", index=False)
tab.to_csv("resultados/backtest_rmse_pb_v2.csv")
Path("resultados/resumen_v2.json").write_text(json.dumps({
    "dictamen": dictamen, "altos_abiertos": altas, "seguimiento": S.set_index("id").estado.to_dict(), "nuevos": len(N),
    "rmse_fuera_de_tiempo_pb": {k: round(v, 1) for k, v in rmse.items()}, "sesgo_pico": round(sesgo, 3),
    "rmse_rodante_12m_pb": tab[12].round(1).to_dict(), "cobertura_banda_90": round(cob, 3), "signos_ok": round(signos, 3)},
    indent=2, ensure_ascii=False) + "\\n")
print("Resultados guardados.")""")

if __name__ == "__main__":
    construir_notebook(C, Path(__file__).resolve().parent / "notebook_v2.ipynb")
    print("notebook_v2.ipynb ejecutado")
