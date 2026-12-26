"""Genera y ejecuta notebook.ipynb, y escribe resultados/ y MEMO_COMITE.md."""
from pathlib import Path

import nbformat
from nbclient import NotebookClient

C = []
md = lambda s: C.append(nbformat.v4.new_markdown_cell(s))  # noqa: E731
code = lambda s: C.append(nbformat.v4.new_code_cell(s))  # noqa: E731

md("""# Del scorecard a la decisión: ¿a qué clientes intervenir y cuánto vale hacerlo?

**Decisión.** Un área de seguimiento de tarjetas puede contactar clientes antes del próximo pago para reducir cupo, ofrecer un plan
o adelantar la cobranza. Intervenir cuesta, y no todos los clientes valen ese costo.

**Datos.** 30.000 clientes reales de tarjeta de Taiwán, 2005 ([Yeh, 2009, UCI](https://doi.org/10.24432/C55S3H), CC BY 4.0). El
[benchmark vecino](../notebook.ipynb) mide si el modelo discrimina; este caso convierte el modelo en puntos y en una política.

**Diseño.** Desarrollo 50% para estimar, validación 25% para elegir el corte y prueba 25% para medir una sola vez.""")
code("""import json
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
import scorecard as S
pd.set_option("display.float_format", lambda v: f"{v:,.3f}")
df = S.cargar(); des, val, pru = S.particiones(df); sc = S.ajustar(des); s = S.Supuestos()
assert set(des.ID).isdisjoint(val.ID) and set(des.ID).isdisjoint(pru.ID) and set(val.ID).isdisjoint(pru.ID)
print({k: len(v) for k, v in {"desarrollo": des, "validación": val, "prueba": pru}.items()}, "| impago:", round(df[S.META].mean(), 4))
print(s)""")
md("""## 1. Tarjeta de puntos

600 puntos equivalen a 20 pagadores por cada impago, y cada 20 puntos duplican esa relación. Más puntos significa menos riesgo.""")
code("""tabla = sc.tabla_puntos()
tabla[["variable", "atributo", "woe", "puntos"]]""")
md("""**Lectura.** El último estado de pago manda: entre usar rotativo y tener dos meses o más de atraso hay más puntos que en
cualquier otra variable. El estado de agosto casi no aporta una vez conocido el de septiembre. UCI documenta los códigos -1 y 1 en
adelante; -2 y 0 se interpretan como "sin consumo" y "usa rotativo", según el uso habitual de estos datos. En julio y junio casi nadie
aparece con un solo mes de atraso, así que los puntos de esas dos filas reflejan el suavizado, no evidencia.""")
code("""M = pd.DataFrame({n: S.metricas(x[S.META].to_numpy(), sc.pd_(x)) for n, x in [("desarrollo", des), ("validación", val), ("prueba", pru)]}).T
sp, pp = sc.puntaje(pru), sc.pd_(pru)
bandas = pd.DataFrame({"banda": pd.cut(sp, [-np.inf, 500, 525, 550, 565, np.inf], labels=["Hasta 500", "501 a 525", "526 a 550", "551 a 565", "Más de 565"]),
                       "impago": pru[S.META].to_numpy(), "pd": pp, "exposicion": pru.exposicion.to_numpy()})
print(M.round(3).to_string())
B = bandas.groupby("banda", observed=True).agg(clientes=("impago", "size"), pd_media=("pd", "mean"), impago_observado=("impago", "mean"), exposicion_media=("exposicion", "mean"))
assert B.impago_observado.is_monotonic_decreasing
B""")
md("""## 2. El corte por valor esperado

El valor de intervenir a un cliente es la pérdida que se evita menos el costo:
$\\;D_i \\cdot LGD \\cdot EAD_i \\cdot e - c$. La exposición es el saldo facturado del último mes. LGD, efectividad $e$ y costo $c$
son **supuestos**; la sección 4 los mueve. Se comparan dos reglas: un corte único de puntaje e intervenir cuando la pérdida
esperada evitada supera el costo.""")
code("""corte = S.corte_optimo(val, sc.puntaje(val), s)
cv = S.curva_corte(val, sc.puntaje(val), s)
pol = S.politicas(pru, sp, pp, corte, s); R = S.evaluar(pru, pol, s)
print(f"Corte elegido en validación: {corte} puntos o menos")
R""")
code("""Path("figuras").mkdir(exist_ok=True)
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
ax[0].plot(cv.corte, cv.valor_por_cliente, color="#176078"); ax[0].axvline(corte, color="#bf7440", ls="--", label=f"Corte: {corte}")
ax[0].axhline(0, color="0.6", lw=1); ax[0].set(title="Valor por cliente según el corte (validación)", xlabel="Intervenir hasta este puntaje", ylabel="NT$ por cliente"); ax[0].legend()
x = R.drop("No intervenir")
ax[1].barh(x.index, x.valor_por_cliente, color=["#9aa7b1", "#176078", "#bf7440"], xerr=[x.valor_por_cliente - x.ic_bajo, x.ic_alto - x.valor_por_cliente], capsize=4)
ax[1].axvline(0, color="0.6", lw=1); ax[1].invert_yaxis(); ax[1].set(title="Valor por cliente en prueba, intervalo 95%", xlabel="NT$ por cliente")
plt.tight_layout(); plt.savefig("figuras/valor_por_politica.png", dpi=130); plt.show()""")
code("""lo, med, hi = R.attrs["dif_perdida_vs_corte"]
mejora = R.valor_por_cliente["Pérdida esperada"] / R.valor_por_cliente["Corte de puntaje"] - 1
print(f"Pérdida esperada menos corte de puntaje: {med:,.0f} NT$ por cliente (95%: {lo:,.0f} a {hi:,.0f}), {mejora:+.0%}")
assert lo > 0""")
md("""**Lectura.** El puntaje ordena bien la probabilidad, pero no sabe cuánto debe cada cliente. El corte único gasta en clientes
riesgosos con saldos pequeños y omite saldos grandes de riesgo medio. La regla de pérdida esperada interviene a más
clientes, capta una proporción de impagos parecida y vale bastante más.""")
md("## 3. ¿La decisión trata distinto a algún grupo?")
code("""G = S.por_grupo(pru, pol["Pérdida esperada"], pp)
G""")
code("""br = G.groupby("dimensión").intervenidos.agg(lambda x: x.max() - x.min())
print("Brecha máxima en la proporción de intervenidos:", {k: f"{100 * v:.1f} pp" for k, v in br.items()})""")
md("""Sexo y edad no entran al modelo. La tabla revisa la decisión, no solo el modelo: compara intervenidos, impagos captados y clientes
intervenidos que sí pagaron. Es una revisión descriptiva; no descarta otras formas de sesgo.""")
md("## 4. ¿Qué tanto depende de los supuestos?")
code("""T = S.sensibilidad(val, pru, sc)
gana = (T["valor_Pérdida esperada"] >= T["valor_Corte de puntaje"]).sum()
print(f"La regla de pérdida esperada vale al menos lo mismo que el corte en {gana} de {len(T)} combinaciones")
T""")
md("""**Lectura.** El nivel del valor cambia mucho con la efectividad y el costo, que aquí son supuestos. El orden entre las dos reglas es
más estable. Antes de aplicar una política así hay que medir la efectividad con un piloto que deje un grupo de control.""")
code("""e = R.loc["Pérdida esperada"]; k = R.loc["Corte de puntaje"]; t = R.loc["Intervenir a todos"]
n0 = lambda v: f"{v:,.0f}".replace(",", ".")
pc = lambda v: f"{100 * v:.0f}%"
memo = f'''# Memo para el comité: intervención temprana en tarjeta

**Recomendación.** Priorizar por pérdida esperada, no por un corte único de puntaje, y probarlo primero en un piloto con grupo de control.

| Política (muestra de prueba, {n0(len(pru))} clientes) | Intervenidos | Impagos captados | Valor por cliente (NT$) | Intervalo 95% |
|---|---|---|---|---|
| Intervenir a todos | {pc(t.intervenidos)} | {pc(t.impagos_captados)} | {n0(t.valor_por_cliente)} | {n0(t.ic_bajo)} a {n0(t.ic_alto)} |
| Puntaje de {corte} o menos | {pc(k.intervenidos)} | {pc(k.impagos_captados)} | {n0(k.valor_por_cliente)} | {n0(k.ic_bajo)} a {n0(k.ic_alto)} |
| Pérdida esperada evitada mayor que el costo | {pc(e.intervenidos)} | {pc(e.impagos_captados)} | {n0(e.valor_por_cliente)} | {n0(e.ic_bajo)} a {n0(e.ic_alto)} |

**Por qué.** El puntaje no ve el saldo. Usar la pérdida esperada agrega {n0(med)} NT$ por cliente (95%: {n0(lo)} a {n0(hi)}).

**Supuestos.** LGD de {pc(s.lgd)}, efectividad de {pc(s.efectividad)} y costo de {n0(s.costo)} NT$ por intervención. No salen de los datos. En {gana} de {len(T)} combinaciones probadas, la regla de pérdida esperada vale al menos lo mismo que el corte.

**Riesgos.** Datos de Taiwán de 2005, un solo periodo y partición aleatoria: falta validación en el tiempo y con cartera propia. El modelo es de seguimiento, no de originación.

**Qué se pide.** Aprobar un piloto que mida la efectividad y el costo reales antes de fijar la política.
'''
Path("MEMO_COMITE.md").write_text(memo, encoding="utf-8")
Path("resultados").mkdir(exist_ok=True)
tabla.drop(columns="bin").round(4).to_csv("resultados/tabla_puntos.csv", index=False)
R.round(4).rename_axis("politica").to_csv("resultados/politicas_prueba.csv"); T.round(2).to_csv("resultados/sensibilidad.csv", index=False)
G.round(4).to_csv("resultados/revision_por_grupo.csv", index=False)
Path("resultados/resumen.json").write_text(json.dumps({"corte": corte, "metricas": M.round(4).to_dict("index"),
    "valor_por_cliente": R.valor_por_cliente.round(1).to_dict(), "dif_perdida_vs_corte_ic95": [round(v, 1) for v in (lo, med, hi)]}, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
print(memo)""")
md("""## Límites

Un solo corte temporal y una partición aleatoria: no hay prueba de estabilidad en el tiempo. La exposición es el saldo facturado, no la
que habría al momento del impago. La efectividad se supone igual para todos. No aplica a originación ni a clientes colombianos.""")

if __name__ == "__main__":
    aqui = Path(__file__).resolve().parent
    nb = nbformat.v4.new_notebook(cells=C)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(aqui)}}).execute()
    nbformat.write(nb, aqui / "notebook.ipynb")
    print("notebook.ipynb ejecutado")
