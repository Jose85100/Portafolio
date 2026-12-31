# Crédito y crecimiento en América Latina con datos observados

## Pregunta

¿Aportan el crédito, la inflación y la inversión del año anterior información para pronosticar el crecimiento del PIB? El ejercicio compara pronósticos anuales retrospectivos de Colombia, Brasil, Chile, México, Perú y Ecuador.

## Datos y procedencia

El snapshot contiene 150 pares país-año de 2000 a 2024 y cuatro indicadores WDI del Banco Mundial. Las respuestas originales, los URL, la fecha de extracción y los SHA-256 están en `data/snapshot-2026-12-30`. Se conservan tres valores ausentes de crédito. No se imputan.

| Variable | Código | Unidad |
| --- | --- | --- |
| Crecimiento del PIB | NY.GDP.MKTP.KD.ZG | % anual |
| Inflación | FP.CPI.TOTL.ZG | % anual |
| Crédito interno al sector privado | FS.AST.PRVT.GD.ZS | % del PIB |
| Formación bruta de capital | NE.GDI.TOTL.ZS | % del PIB |

Fuente y atribución [Banco Mundial, World Development Indicators](https://databank.worldbank.org/source/world-development-indicators) y sus proveedores. Consulte los [términos de uso](https://data.worldbank.org/summary-terms-of-use). Los indicadores pueden revisarse. El crédito incluye entidades financieras según la cobertura de cada país.

## Modelo y evaluación

Se estima una regresión ridge con efectos de país sobre variables rezagadas un año. La penalización fija es 10 y se aplica a los coeficientes de las cuatro variables estandarizadas. Los efectos de país quedan sin penalizar.

$$
\min_{a_c,\beta}\sum_{c,t\in\mathcal{T}}(g_{ct}-a_c-z_{c,t-1}'\beta)^2+10\|\beta\|_2^2.
$$

Cada año de 2016 a 2024 se entrena exclusivamente con años anteriores. La media y la escala se estiman en entrenamiento. Se comparan persistencia y media histórica por país sobre las mismas observaciones con MAE y RMSE en puntos porcentuales.

En 54 pronósticos país-año, la media histórica obtiene MAE 3,551 y RMSE 4,957. Ridge obtiene MAE 3,828 y RMSE 5,633. El notebook incluye una sensibilidad que excluye 2020 de la evaluación.

## Límites

Es un ejercicio fuera de tiempo con una sola versión revisada de los datos. No reconstruye la información disponible en cada fecha de publicación. El crédito/PIB comparte denominador con otras variables macroeconómicas. Los coeficientes no identifican efectos causales. La muestra pequeña y el choque de 2020 afectan la comparación de errores.

## Reproducir

Desde la raíz, con NumPy y las dependencias de notebooks instaladas

```sh
python -m unittest discover -s 01-economics-and-econometrics/01-macroeconomics/10-credit-cycle-latam-observed/tests -v
```

Abra `credit_cycle.ipynb` desde la carpeta del proyecto o la raíz. Para obtener otra versión sin sobrescribir el snapshot, ejecute `python scripts/fetch.py --out /ruta/nueva` desde esta carpeta. Una nueva extracción puede cambiar los resultados.

Referencia sobre regularización [Hoerl y Kennard (1970)](https://doi.org/10.1080/00401706.1970.10488634).
