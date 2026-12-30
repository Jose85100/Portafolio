# Caso integrado de liquidez y decisión

Una tesorería debe elegir entre tres niveles de actividad con flujos de caja inciertos. El caso combina el [modelo de liquidez](../../04-quant-strategy-and-products/treasury-and-alm/06-liquidity-waterfall-stress/) con la [regla de arrepentimiento máximo](../../06-strategy-innovation-and-leadership/22-decision-minimax-regret/).

Cada escenario genera un registro de caja y deuda. Se resta un costo de oportunidad hipotético al valor neto final. Una acción es elegible si el déficit máximo del colchón no supera 6 en ningún escenario. El criterio compara cada acción elegible con la mejor acción factible en cada escenario.

El ejemplo es sintético, de dos periodos y sin probabilidades asignadas. No estima demanda, capital regulatorio ni efectos causales. Para una aplicación se necesitan flujos observados, costos validados, escenarios aprobados y restricciones contractuales completas.

```sh
python 00-proyectos-insignia/05-validacion-decisiones-multidisciplinarias/run.py
python -m unittest discover -s 00-proyectos-insignia/05-validacion-decisiones-multidisciplinarias/tests -v
```
