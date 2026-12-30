# Calibración de PD con probabilidades individuales

Compara incumplimientos observados con la distribución Poisson binomial que resulta de las PD individuales. La suma esperada es Σpᵢ y la varianza bajo independencia es Σpᵢ(1−pᵢ). Se reportan Brier y un valor p bilateral de colas iguales, discreto y potencialmente conservador.

El cálculo supone Bernoulli independientes condicionales a las PD. En crédito, los factores comunes y la incertidumbre de estimación pueden invalidar ese supuesto. Use el resultado como diagnóstico condicionado y compleméntelo con análisis por cosecha y dependencia. El límite de 2.000 observaciones evita un costo cuadrático excesivo.

```sh
python -m unittest discover -s 03-financial-risk/01-credit-risk/credit-risk-products/pd-calibration-count-audit/tests -v
```

Las pruebas utilizan casos pequeños con distribución conocida. No se emplean datos de clientes.

Referencia metodológica sobre la distribución Poisson binomial [Hong (2013)](https://doi.org/10.1016/j.csda.2012.10.006). Esta implementación usa convolución iterativa y no el algoritmo de Fourier del artículo.

