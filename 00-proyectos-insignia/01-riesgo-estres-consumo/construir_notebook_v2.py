"""Genera y ejecuta notebook_v2.ipynb del proyecto 01 (estrés de consumo, versión 2)."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import construir_notebook  # noqa: E402

C = []
md = lambda s: C.append(("md", s))  # noqa: E731
code = lambda s: C.append(("code", s))  # noqa: E731

md("""# Estrés de consumo, versión 2: del dictamen de validación a límites utilizables

La [validación independiente](../02-validacion-modelo-satelite) no aprobó la [primera versión](notebook.ipynb) para fijar
límites: se disparaba fuera de muestra, sus rezagos cambiaban en cada corte y su escenario severo era más suave que el pico de
2024. Esta versión responde a esos hallazgos y recalcula escenarios, pérdida y apetito. La primera se conserva como referencia.

| Hallazgo | Cambio |
|---|---|
| H1, H2 · Desempeño | La persistencia pasa de la mora rezagada al error: regresión de niveles con errores AR(1). |
| H3 · Estabilidad | Rezago fijo de 12 meses, sin búsqueda en rejilla. |
| H4 · Colinealidad | Sale la inflación; quedan la tasa de política y el crecimiento del crédito. |
| H6 · Escenario severo | Repite el ciclo observado desde 2021 sobre las condiciones de hoy, a 36 meses. |
| H7 · LGD supuesta | La pérdida se reporta como rango. |

$$\\text{logit}(ICV90_t) = c + \\beta_1\\,TPM_{t-12} + \\beta_2\\,g_{t-12} + \\delta\\,\\text{alivios}_t + u_t, \\qquad u_t = \\phi u_{t-1} + \\varepsilon_t$$""")

code("""import sys, warnings, json
from pathlib import Path
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path.cwd())); sys.path.insert(0, str(Path.cwd().parent))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
import estres as E
import estres_v2 as E2
pd.set_option("display.float_format", lambda v: f"{v:,.4f}")
FIG = Path("figuras"); s = E.series_consumo(); p = E.por_producto(); d = E.base_modelo(s)
m = E2.ajustar(d)
ee = pd.Series(np.sqrt(np.diag(m.cov)), index=m.cov.index)
coef = pd.concat([m.params, pd.Series({"phi": m.phi})])
print(f"Estimación con datos hasta {m.fin}, n = {len(m.residuos)}")
pd.DataFrame({"coeficiente": coef, "error_estandar": ee, "z": coef / ee})""")
md("""**Lectura.** Los dos canales tienen el signo esperado: un punto más de tasa o un crédito que creció más rápido hace un año
elevan la mora de hoy. El coeficiente del crédito es menos preciso que el de la tasa, y las bandas recogen esa incertidumbre.""")

md("""## 1. Escenarios: repetir un ciclo que ya ocurrió

El severo toma los cambios mes a mes de la tasa de política y del crédito desde el inicio del ciclo de alzas de 2021 y los aplica
sobre los niveles de hoy. El adverso aplica la mitad y el base mantiene las condiciones actuales. Así tasa y crédito se mueven
juntos como lo hicieron en la historia, en vez de recibir choques independientes.""")
code("""esc = E2.escenarios(d)
print("Inicio del ciclo de referencia:", E2.inicio_ciclo(d))
pd.DataFrame({k: {"TPM máxima (%)": v.tpm.max(), "crédito, máximo (%)": v.crec.max(), "crédito, mínimo (%)": v.crec.min()}
              for k, v in esc.items()}).T.round(1)""")
code("""proy = {k: E2.proyectar(m, d, v) for k, v in esc.items()}
bd = {k: E2.bandas(m, d, v) for k, v in esc.items()}
P = pd.DataFrame(proy); maximo = d.icv90.max()
fig, ax = plt.subplots(figsize=(10, 4.5))
hist = 100 * s.icv90.loc["2021-01":]
eje = list(hist.index) + list(P.index); pos = {x: i for i, x in enumerate(eje)}
ax.plot([pos[x] for x in hist.index], hist, color="k", lw=2, label="Observado")
for k, col in zip(P, ["tab:blue", "tab:orange", "tab:red"]):
    xs = [pos[x] for x in P.index]
    ax.plot(xs, 100 * P[k], color=col, label=k)
    if k != "Adverso":
        ax.fill_between(xs, 100 * bd[k].p05, 100 * bd[k].p95, color=col, alpha=.12)
ax.axhline(100 * maximo, color="0.4", ls="--", lw=1, label=f"Máximo observado ({maximo:.2%})")
ax.set_xticks(range(0, len(eje), 12)); ax.set_xticklabels(eje[::12]); ax.grid(alpha=.3); ax.legend(loc="upper left")
ax.set_title("ICV 90+ de consumo (%), versión 2; bandas del 90% para base y severo")
plt.tight_layout(); plt.savefig(FIG / "escenarios_v2.png", dpi=130); plt.show()
resumen = pd.DataFrame({"pico": P.max(), "mes_pico": P.idxmax(), "p05_en_pico": {k: bd[k].p05[P[k].idxmax()] for k in P},
                        "p95_en_pico": {k: bd[k].p95[P[k].idxmax()] for k in P}})
assert resumen.pico["Severo"] > maximo and resumen.pico.is_monotonic_increasing
resumen""")
code("""a = E2.estres_inverso(m, d, maximo)
alza = a * (esc["Severo"].tpm.max() - d.tpm.loc[m.fin])
print(f"Estrés inverso: basta el {a:.0%} del ciclo de 2021 (cerca de {alza:.1f} pp de alza en la TPM, con su ciclo de crédito) "
      f"para volver al máximo observado de {maximo:.2%}.")""")
md("""**Lectura.** El estrés inverso es la cifra más útil para un comité: no pregunta qué tan malo es el peor escenario, sino qué
tan poco hace falta para volver al peor momento conocido. El severo lleva la tasa a niveles que la muestra no contiene, así
que ahí el modelo extrapola y su banda es ancha.""")

md("## 2. Pérdida incremental por escenario")
code("""betas = E.sensibilidades_producto(p, s)
imp = E.impacto_perdida(proy, s, p, betas)
rango = E2.rango_perdida(imp)
print("Pérdida incremental aproximada, billones de pesos (LGD supuesta y ±15 pp):")
rango.round(2)""")
code("""tab = imp.pivot(index="producto", columns="escenario", values="perdida_incremental")[list(E2.INTENSIDAD)] / 1e12
part = tab["Severo"] / tab["Severo"].sum()
print(f"{part.idxmax()} concentra {part.max():.0%} de la pérdida severa.")
tab.round(2)""")

md("""## 3. Límites de apetito recalculados

Apetito y tolerancia siguen siendo los percentiles 75 y 90 de cada producto. Cambian dos cosas: la capacidad usa el severo
nuevo, y se añade el estado que tendría cada producto en su pico del escenario **base**, para ver qué límites se cruzarían sin
ningún choque.""")
code("""apetito = E2.marco_apetito(p, imp, betas)
apetito""")
code("""cruza = apetito.index[apetito.estado_en_base != "Verde"].tolist()
rojos = apetito.index[apetito.estado_en_base == "Rojo"].tolist()
print(f'''Memo para el comité
1. Sin ningún choque, el ICV 90+ iría de {s.icv90.iloc[-1]:.2%} a {resumen.pico["Base"]:.2%} por la maduración del crédito y la tasa ya vigente.
2. En ese base cruzarían su apetito: {", ".join(cruza) if cruza else "ninguno"}; en rojo: {", ".join(rojos) if rojos else "ninguno"}.
3. Severo: pico de {resumen.pico["Severo"]:.2%} y pérdida incremental de {rango.loc["Severo", "LGD baja"]:.1f} a {rango.loc["Severo", "LGD alta"]:.1f} billones.
4. Con el {a:.0%} del ciclo de 2021 se vuelve al máximo observado.
Decisión propuesta: fijar los límites con esta tabla y revisar la originación de los productos que cruzan apetito en el base.''')""")
md("""**Límites.** Datos agregados, no créditos. El ICV se mueve con castigos y no es una PD. Las LGD son supuestos. Las bandas son
condicionales a la trayectoria macro. La capacidad de rotativo es indicativa porque ese producto sigue poco al sistema. La
especificación se eligió conociendo el ciclo 2022–2024. El dictamen sobre esta versión está en la
[segunda validación](../02-validacion-modelo-satelite/notebook_v2.ipynb).""")
code("""Path("resultados/resumen_v2.json").write_text(json.dumps({
    "fin_muestra": m.fin, "coeficientes": coef.round(5).to_dict(), "pico_por_escenario": resumen.pico.round(5).to_dict(),
    "mes_pico": resumen.mes_pico.to_dict(), "estres_inverso_fraccion_ciclo": round(a, 3),
    "perdida_billones": rango.round(3).to_dict("index"), "estado_actual": apetito.estado.to_dict(),
    "estado_en_base": apetito.estado_en_base.to_dict()}, indent=2, ensure_ascii=False) + "\\n")
P.rename_axis("mes").to_csv("resultados/proyeccion_escenarios_v2.csv")
apetito.to_csv("resultados/limites_apetito_v2.csv")
print("Resultados guardados.")""")

if __name__ == "__main__":
    construir_notebook(C, Path(__file__).resolve().parent / "notebook_v2.ipynb")
    print("notebook_v2.ipynb ejecutado")
