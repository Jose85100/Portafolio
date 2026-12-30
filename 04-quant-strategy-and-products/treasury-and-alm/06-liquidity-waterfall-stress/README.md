# Liquidez bajo estrés con línea comprometida

El ejercicio calcula la caja por periodo a partir de flujos, intereses y movimientos de una línea. La tasa anual efectiva se convierte a la frecuencia elegida. El interés se calcula sobre el saldo dispuesto al inicio del periodo.

La identidad es caja final = caja inicial + entradas − salidas − intereses + disposiciones − pagos de la línea. La línea se utiliza para cubrir el colchón hasta su límite. El excedente sobre el colchón permite amortizarla. Una caja negativa registra un déficit acumulado sin financiar. El modelo no estima probabilidades de incumplimiento ni incorpora penalizaciones, vencimientos o restricciones contractuales adicionales.

```sh
python -m unittest discover -s 04-quant-strategy-and-products/treasury-and-alm/06-liquidity-waterfall-stress/tests -v
```

Las pruebas usan flujos hipotéticos y verifican conservación, límite y recuperación.
