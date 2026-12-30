# Verificación temporal de citas

El validador compara una cita literal con una versión del documento suministrado. La fecha de vigencia describe cuándo aplica el texto según el registro. La fecha de conocimiento limita la consulta a las versiones disponibles en ese momento.

Los intervalos incluyen el inicio y excluyen el final. Si no hay una versión compatible se devuelve un estado sin resolver. Los solapamientos ambiguos generan un error. Una coincidencia literal acredita presencia textual en el registro consultado. La autenticidad de la fuente, la interpretación jurídica y la aplicabilidad al caso requieren revisión independiente.

```sh
python -m unittest discover -s 07-legal-tech/03-validador-de-citas/bitemporal-citation-audit/tests -v
```

Los textos y fechas de las pruebas son ficticios.
