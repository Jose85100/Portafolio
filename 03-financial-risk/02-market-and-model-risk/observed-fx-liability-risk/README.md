# Riesgo cambiario de un pasivo en dólares

## Pregunta

¿Cómo se comportan el VaR y el Expected Shortfall de un aumento del costo en COP de una obligación en USD? Se comparan una ventana histórica y una aproximación normal con la TRM observada.

## Datos

La [Superintendencia Financiera de Colombia publica la TRM](https://www.datos.gov.co/d/32sa-8pi3) en el Portal de Datos Abiertos. El extracto incluye 1.897 vigencias cuyo inicio cae entre 2018 y 2025. La última termina en enero de 2026. El JSON original, la tabla normalizada, el URL, la fecha y los hashes están en `data/snapshot-2026-12-30`. Se conserva la atribución a la SFC. El conjunto fuente y sus adaptaciones se distribuyen bajo [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## Modelo

Para un pasivo fijo de \(N\) dólares, el incremento de costo es \(N(P_t-P_{t-1})\). El cambio relativo es

$$
L_t=\frac{P_t}{P_{t-1}}-1.
$$

Un valor positivo representa mayor costo en COP. Las observaciones son cambios entre inicios de vigencia consecutivos. El intervalo puede abarcar fines de semana y festivos.

El VaR histórico es el cuantil empírico \(q_\alpha\). El ES se calcula como \(q_\alpha+\frac{1}{1-\alpha}\frac{1}{n}\sum_i (L_i-q_\alpha)_+\), que incluye la masa parcial del cuantil. La alternativa normal usa media y desviación muestral de la ventana. Se evalúan pronósticos con 250 cambios anteriores, desde enero de 2022, al 97,5 %.

## Evaluación y límites

Se reportan excedencias, pérdida de cuantiles y la prueba de cobertura incondicional de Kupiec. Su valor p asintótico supone un modelo de excedencias independientes bajo la hipótesis nula. No evalúa por sí solo independencia temporal ni la calidad del ES. La TRM es una referencia y no una cotización ejecutable. No se observan pasivos de una entidad ni costos de cobertura.

También se contrasta la independencia de primer orden mediante las transiciones de excedencias y se combina con la cobertura incondicional. Los valores p son asintóticos y pueden ser imprecisos con pocas transiciones.

El ejemplo de cobertura usa un nominal y una tasa forward hipotéticos. Para una fracción cubierta h, la pérdida incremental es N[(1−h)P₀L + h(F−P₀)]. Se omiten márgenes, costos de transacción y riesgo de contraparte.

En 946 pronósticos por método se observan 23 excedencias históricas y 35 normales. La pérdida de cuantiles media es ligeramente menor para la aproximación normal. Las métricas responden a criterios distintos.

El VaR histórico tiene una frecuencia cercana al 2,5 % esperado, pero las excedencias se agrupan. El valor p del contraste de independencia es aproximadamente 0,0000685. La cobertura marginal por sí sola resulta insuficiente en esta muestra.

## Reproducir

```sh
python -m unittest discover -s 03-financial-risk/02-market-and-model-risk/observed-fx-liability-risk/tests -v
```

Abra `fx_liability.ipynb` desde la carpeta del proyecto o la raíz. Para descargar otro snapshot ejecute `python scripts/fetch.py --out /ruta/nueva` desde esta carpeta. Se requieren NumPy, SciPy y Matplotlib para el notebook.

Referencias metodológicas [Kupiec (1995)](https://doi.org/10.3905/jod.1995.407942) y [Acerbi y Tasche](https://arxiv.org/abs/cond-mat/0104295).
El contraste de transiciones sigue el enfoque de [Christoffersen (1998)](https://users.ssc.wisc.edu/~behansen/718/Christoffersen1998.pdf).
