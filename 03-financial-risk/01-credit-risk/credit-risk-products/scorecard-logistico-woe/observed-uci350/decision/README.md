# Del scorecard a la decisión: a qué clientes intervenir

**Decisión.** Un área de seguimiento de tarjetas elige a qué clientes contactar antes del próximo pago, sabiendo que intervenir cuesta.

**Resultado.** Un corte único de puntaje no es la mejor regla, porque el puntaje no ve cuánto debe cada cliente. Priorizar por pérdida
esperada vale 991 NT$ por cliente frente a 601 del corte, en una muestra de prueba que no intervino en ninguna elección. La diferencia es
de 389 NT$ (intervalo del 95%: 286 a 494) **bajo los supuestos declarados** de pérdida, efectividad y costo.

![Valor por política](figuras/valor_por_politica.png)

- [Memo de una página para el comité](MEMO_COMITE.md)
- [Notebook con el desarrollo](notebook.ipynb)
- [Tarjeta de puntos](resultados/tabla_puntos.csv), [políticas](resultados/politicas_prueba.csv),
  [sensibilidad](resultados/sensibilidad.csv) y [revisión por sexo y edad](resultados/revision_por_grupo.csv)

## Datos y método

30.000 clientes reales de tarjeta de Taiwán, 2005 ([Yeh, 2009, UCI](https://doi.org/10.24432/C55S3H), CC BY 4.0), con la misma huella y la
misma muestra de prueba del [benchmark](../README.md). Desarrollo 50%, validación 25% para elegir el corte y prueba 25%. En prueba, el
AUC es 0,742.

La exposición es el saldo facturado del último mes. LGD de 75%, efectividad de 20% y costo de 1.500 NT$ son supuestos, no estimaciones. La
regla de pérdida esperada supera al corte en las nueve combinaciones de efectividad y costo que se probaron.

## Límites

Un solo periodo y partición aleatoria: no hay prueba en el tiempo. No es un score de originación ni aplica a clientes colombianos. La
efectividad debe medirse con un piloto y un grupo de control antes de fijar una política.

## Reproducir

```bash
pip install -r requirements-research.txt   # desde la raíz del repositorio
python construir_notebook.py               # desde esta carpeta
python -m unittest discover -s tests -v
```
