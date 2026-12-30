# Evaluación de predicción con abstención

Para cada probabilidad binaria se acepta la clase más probable si su confianza supera o iguala un umbral. Se reportan la cobertura, la tasa de error entre casos aceptados y el Brier sobre toda la muestra. Sin casos aceptados, el riesgo selectivo queda indefinido.

La confianza no garantiza calibración. El umbral debe elegirse en una muestra de validación y evaluarse en otra. Conviene revisar cobertura y riesgo por grupo y periodo cuando exista una base suficiente. Estas métricas no prueban equidad ni robustez ante cambios de distribución.

```sh
python -m unittest discover -s 05-artificial-intelligence-and-computational-systems/08-ai-reliability-security-and-governance/selective-prediction-audit/tests -v
```

Las pruebas usan probabilidades hipotéticas.
