# Decisión bajo incertidumbre con arrepentimiento máximo

Para cada escenario se compara el valor de cada acción con la mejor acción factible de ese escenario. Se elige la acción factible en todos los escenarios que minimiza la mayor pérdida de oportunidad. Se conservan los empates.

Es una regla de decisión sin probabilidades de escenario. Los resultados dependen del conjunto de escenarios, las restricciones y la escala de valores. Para decisiones de capital se recomienda contrastarla con EVA esperado, límites de liquidez y análisis de sensibilidad.

```sh
python -m unittest discover -s 06-strategy-innovation-and-leadership/22-decision-minimax-regret/tests -v
```

El ejemplo de prueba usa valores hipotéticos.

La matriz de arrepentimientos devuelve `NaN` para las combinaciones inviables. Las acciones elegibles deben satisfacer las restricciones en todos los escenarios.

Referencia sobre teoría de decisión [Savage (1951)](https://doi.org/10.1080/01621459.1951.10500768).

