# Bisección con diagnóstico numérico

La pregunta es si una ecuación escalar tiene una raíz dentro de un intervalo y con qué precisión se aproxima. El método requiere continuidad y signos opuestos en los extremos, salvo cuando uno ya es una raíz. El cambio de signo por sí solo no prueba continuidad ni unicidad.

La función devuelve raíz, residuo, intervalo, iteraciones y motivo de terminación. El intervalo controla el error en la raíz bajo los supuestos del método. Un residuo pequeño no garantiza un error pequeño si la función es casi plana. Una terminación por precisión o límite de iteraciones se marca como no convergente.

```sh
python -m unittest discover -s 02-mathematics-statistics-and-quant/advanced-research/bracketed-root-diagnostics/tests -v
```

Las pruebas usan funciones con raíces conocidas y extremos inválidos. La bisección es un método clásico de búsqueda de raíces.
