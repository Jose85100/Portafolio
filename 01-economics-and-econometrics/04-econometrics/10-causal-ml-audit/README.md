# Laboratorio de aprendizaje causal

Estima el efecto medio de un tratamiento binario con AIPW y evalúa el valor de una política fija. La demostración usa datos sintéticos con ATE poblacional conocido de 1. Los modelos auxiliares de referencia son regresiones lineales y logísticas regularizadas. `crossfit` acepta una función `nuisance` que entrena otros modelos y devuelve propensión y medias potenciales en el conjunto reservado.

## Identificación

El objetivo es E[Y(1)−Y(0)]. Se requieren consistencia, ausencia de interferencia, ignorabilidad condicional en las covariables observadas y positividad. El ajuste doblemente robusto permite consistencia bajo condiciones apropiadas si se especifica correctamente la propensión o las medias. La inferencia con modelos flexibles exige condiciones de tasas y regularidad que este ejemplo no verifica.

Para cada observación se calcula

```math
\psi_i = \hat m_1(X_i)-\hat m_0(X_i)
+ \frac{D_i(Y_i-\hat m_1(X_i))}{\hat e(X_i)}
- \frac{(1-D_i)(Y_i-\hat m_0(X_i))}{1-\hat e(X_i)}.
```

El promedio estima el ATE. Las predicciones auxiliares se generan fuera del fold. Los grupos, cuando se proporcionan, permanecen completos en cada fold. Los intervalos son normales asintóticos con errores por función de influencia, agrupados si se indica. Con pocos grupos se necesita otro método de inferencia.

## Controles y límites

Se informa el rango de propensiones, la fracción extrema y el tamaño efectivo de los pesos. No se recortan propensiones automáticamente. Un mal solapamiento puede hacer inestable la estimación. Los folds aleatorios requieren unidades intercambiables. Para series temporales se necesita un diseño de evaluación temporal específico.

La política de ejemplo se fija antes de evaluar. Si se aprende una política con los mismos resultados, se requiere una muestra independiente para evaluar su valor. La validación sintética comprueba el cálculo bajo supuestos conocidos. No demuestra ignorabilidad en datos reales.

## Ejecución

Desde la raíz, con NumPy y SciPy instalados

```sh
python 01-economics-and-econometrics/04-econometrics/10-causal-ml-audit/benchmark.py
python -m unittest discover -s 01-economics-and-econometrics/04-econometrics/10-causal-ml-audit/tests -v
```

Referencias metodológicas: Chernozhukov et al. (2018), Double/debiased machine learning for treatment and structural parameters, The Econometrics Journal. Robins, Rotnitzky y Zhao (1994), Estimation of regression coefficients when some regressors are not always observed, JASA.

## Notebook

[laboratorio_aipw.ipynb](laboratorio_aipw.ipynb) desarrolla la pregunta, los supuestos, la estimación y la evaluación de una política con datos simulados. Ejecute las celdas en orden desde esta carpeta o desde la raíz. La integración continua ejecuta también el notebook en un kernel de Jupyter.

