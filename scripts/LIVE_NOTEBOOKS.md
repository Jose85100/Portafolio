# Cuadernos con datos externos

La regresión completa puede omitir un cuaderno de mercado cuando no dispone de una captura local. En ese caso `results.json` registra `skipped_live` y la causa. El cuaderno SPY requiere cotizaciones de Cboe y su captura no está incluida en el repositorio. Una omisión no acredita su ejecución.

Para intentar la descarga y exigir la ejecución completa:

```sh
python scripts/execute_notebooks.py --all --require-live
```

También se puede ejecutar el cuaderno individualmente pasando su ruta al ejecutor. En ese modo una descarga fallida sin captura local produce un error. Las condiciones de uso de Cboe deben revisarse antes de distribuir capturas.
