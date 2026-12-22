# José Gabriel Orosco Jiménez — dossier de evidencia cuantitativa

**Quantitative Risk · Macro-Financial Research · Financial Decision Engineering**

Economista y profesional en Innovación y Economía de Datos. Mi trabajo combina modelos financieros, inferencia econométrica, validación independiente, ingeniería de datos y evaluación de decisiones de negocio. Este dossier permite evaluar esas capacidades sin confundir un proyecto personal de investigación con un modelo institucional autorizado.

**English summary.** I build and challenge quantitative models connecting portfolio risk, macroeconomic scenarios, financial decisions and reproducible data pipelines. Selected work below includes empirical credit-risk research, out-of-time model validation, causal inference on interest-rate ceilings, an auditable IFRS 9 numerical laboratory and a C++17 weighted-tail risk engine. Each case discloses its assumptions, evidence and limits. These are research and engineering artifacts, not claims of approved regulatory models or production deployment.

## 1. Seis demostraciones y una conexión estratégica

| Capacidad | Caso y evidencia trazable | Decisión o criterio de revisión |
|---|---|---|
| **Riesgo de crédito / macrofinanzas** | [Estrés y apetito](01-riesgo-estres-consumo/README.md). ICV 90+ de consumo: 2,30% (abr. 2022) → 4,77% (ene. 2024); libre inversión y tarjeta aportan el 81% del cambio atribuido. Panel de 42 entidades: +10 pb de mora 31–60 días se asocian con +3,4 pb de mora 90+ el trimestre siguiente. | Priorizar señales de alerta temprana y segmentación. La descomposición identifica deterioro dentro de producto, no identifica por sí sola el efecto causal de originación. |
| **Riesgo de modelo / validación** | [Informe](02-validacion-modelo-satelite/README.md) · [Registro de hallazgos](02-validacion-modelo-satelite/resultados/hallazgos.csv) · [Backtest](02-validacion-modelo-satelite/resultados/backtest_rmse_pb.csv). Ocho hallazgos, cuatro altos; retador GLS con errores AR(1) reduce RMSE a 12 meses de 135,14 a 71,21 pb. | Rechazar el modelo original para límites y estrés de capital; reservarlo para monitoreo descriptivo. Recalibrar severidad y repetir validación. |
| **IFRS 9 / gobierno de evidencia** | [Caso IFRS 9](../03-financial-risk/01-credit-risk/credit-risk-products/ifrs9-investigacion-cuantitativa/README.md): 1.237 filas, 18 cortes ICETEX; edición observada y [motor matemático](../03-financial-risk/01-credit-risk/credit-risk-products/ifrs9-investigacion-cuantitativa/src/ifrs9_engine.py) separados. | Distinguir prevalencia observada de PD, LGD, EAD y ECL. Exigir pérdidas, recuperaciones, flujos y escenarios autorizados por contrato para estimación y backtesting institucional. |
| **Econometría e identificación causal** | [Techo de usura](04-usura-racionamiento-credito/README.md): estudio de eventos apilado, efectos fijos, falsación y bootstrap de semanas. Descenso relativo de tasa de 0,34 pp y de cantidad de 2,8% en celdas próximas al techo ante recortes. | Evaluar evidencia compatible con racionamiento en el margen extensivo bajo los supuestos del diseño; descartar la primera especificación por tendencias previas. |
| **Ingeniería cuantitativa / riesgo de mercado** | [Weighted Tail Audit C++17](../04-quant-strategy-and-products/risk-engines/weighted-tail-audit/README.md) · [Checks registrados](../04-quant-strategy-and-products/risk-engines/weighted-tail-audit/results/checks.json): 4.024 comprobaciones y 500 ensayos de propiedades en el artefacto registrado; oráculo racional y paridad Python/C++. | Verificar la integración del ES con escenarios de distinto peso, incluyendo masa fraccional en el umbral. No confundir precisión numérica con calibración de mercado ni ERM en producción. |
| **Plataformas, datos y controles** | [Risk Data Platform](../05-artificial-intelligence-and-computational-systems/data-engineering/risk-data-platform/README.md): 68 filas no conciliadas; exclusión completa del corte 2025-06-30 (incluye tres filas conciliadas); hashes y publicación atómica. | Evitar que indicadores incorporen cortes parciales. Conservar rechazos, linaje y semántica; no extrapolar a cartera contractual o inferencia causal. |
| **Estrategia financiera / asignación de capital** | [Caso de inversión](03-caso-negocio-credito-digital/README.md): modelo mensual de cinco años; combinación tarjeta + libre inversión arroja TIR 23,7% bajo los supuestos del escenario y 800.000 clientes de tarjeta. | Contrastar rentabilidad, fondeo, pérdidas, crecimiento, CAC y capital; no aprobar una inversión por una TIR sin actualizar costos, precios y distribuciones de pérdidas. |

Los datos observados, estimaciones estadísticas, supuestos paramétricos y simulaciones cumplen funciones diferentes. Las cifras de los casos se refieren a sus cortes originales, no son cifras de mercado actuales ni resultados laborales atribuidos a Bold o KPMG.

## 2. Mini caso de comité: cuándo rechazar un modelo propio

![Modelo satélite evaluado fuera de tiempo](02-validacion-modelo-satelite/figuras/fuera_de_tiempo.png)

El caso más útil para evaluar criterio profesional no es un modelo que siempre gana: es aquel que falla una prueba material y tiene tratamiento explícito.

**Pregunta:** ¿un modelo satélite que proyecta la tasa de mora de consumo puede orientar límites de apetito y pruebas de estrés?

**Prueba:** se estiman especificaciones con información disponible en cada origen temporal y se comparan pronósticos con referentes simples. La métrica es RMSE en puntos básicos; un pb equivale a 0,01 puntos porcentuales.

| Horizonte rodante | Desarrollador | Paseo aleatorio | Retador remediado |
|---|---:|---:|---:|
| 1 mes | 19,01 | 17,16 | 22,95 |
| 3 meses | 55,97 | 47,49 | 56,35 |
| 6 meses | 94,08 | 69,41 | 67,69 |
| 12 meses | 135,14 | 103,05 | 71,21 |

Fuente: [CSV de resultados](02-validacion-modelo-satelite/resultados/backtest_rmse_pb.csv). El retador mejora aproximadamente un 47,3% respecto al desarrollador y un 30,9% respecto al paseo aleatorio a doce meses; **no** gana a uno ni tres meses. En el horizonte del riesgo estratégico, la mejora es relevante; no justifica una aprobación omnicanal ni reemplaza la recalibración del severo. El contraste Diebold–Mariano reportado a doce meses (p = 0,002) utiliza 21 orígenes solapados: requiere cautela en la inferencia.

**Dictamen del ejercicio:** no aprobado para capital ni límites; monitoreo descriptivo con restricciones. La hipótesis macroeconómica debe contrastarse, el escenario severo (4,27%) debe considerar el máximo observado (4,77%) y la colinealidad tasa-inflación requiere tratamiento.

**Evidencia:** [implementación](02-validacion-modelo-satelite/validacion.py), [hallazgos H1–H8 y remediación](02-validacion-modelo-satelite/resultados/hallazgos.csv), [protocolo](02-validacion-modelo-satelite/README.md) y [pruebas](tests/test_insignia.py).

## 3. Matemáticas que se traducen en controles de riesgo

Para pérdidas discretas L_i y probabilidades normalizadas p_i, el Expected Shortfall de confianza α se puede obtener mediante

`ES_α = min_q [q + (1/(1−α)) Σ_i p_i max(L_i−q,0)]`.

El contrato numérico debe respetar la masa de probabilidad; no se toman todos los átomos de una frontera y se divide por una masa menor. Ejemplo controlado del motor: una pérdida 100 con probabilidad 1% y pérdida 0 con probabilidad 99%, para α=97,5%, produce VaR=0 y ES=40. La cola del 2,5% contiene 1% de pérdida 100 y 1,5% de pérdida cero.

La [comparación contra oráculo racional](../04-quant-strategy-and-products/risk-engines/weighted-tail-audit/results/accuracy.csv) registra el caso `boundary_atom`, junto con pesos nulos, pérdidas negativas y escalas extremas. Es un control de corrección matemática que resulta útil para riesgo, tesorería y simuladores de escenarios. No demuestra representatividad de las probabilidades de una cartera.

## 4. Reproducción por un evaluador

Desde la raíz del repositorio completo, siguiendo las dependencias del caso:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-research.txt
python -m unittest discover -s 00-proyectos-insignia/tests -v
```

Los datos procesados de los insignia están versionados; el README de [la capa de datos](datos/README.md) explica cómo reconstruirlos. Para el laboratorio C++17 usar Linux y los prerrequisitos de su propia documentación:

```bash
bash 04-quant-strategy-and-products/risk-engines/weighted-tail-audit/run.sh
```

Este dossier referencia resultados registrados, no certifica una nueva ejecución completa. Revisar las pruebas y el entorno de cada proyecto, el [estado de madurez](../PROJECT_MATURITY.md), y los límites de la evidencia antes de utilizar un modelo en producción.

## 5. Cómo revisar el portafolio según la decisión

- **CRO / Head of Risk:** [caso de estrés](01-riesgo-estres-consumo) → [dictamen independiente](02-validacion-modelo-satelite) → [IFRS 9](../03-financial-risk/01-credit-risk/credit-risk-products/ifrs9-investigacion-cuantitativa).
- **Quant / Model Risk:** [backtest y hallazgos](02-validacion-modelo-satelite) → [motor C++17](../04-quant-strategy-and-products/risk-engines) → [auditoría de cola ponderada](../04-quant-strategy-and-products/risk-engines/weighted-tail-audit).
- **Economista investigador:** [techo de usura](04-usura-racionamiento-credito) → [econometría](../01-economics-and-econometrics/04-econometrics) → [macrofinanzas](../01-economics-and-econometrics/05-macrofinance).
- **Director de finanzas / estrategia:** [caso de inversión](03-caso-negocio-credito-digital) → [plataforma de datos](../05-artificial-intelligence-and-computational-systems/data-engineering/risk-data-platform).
- **Arquitectura de IA y datos:** [plataforma reproducible](../05-artificial-intelligence-and-computational-systems/data-engineering/risk-data-platform) → [catálogo técnico de IA](../05-artificial-intelligence-and-computational-systems). La arquitectura es un campo de investigación y prototipado; no equivale a demostrar un sistema productivo operado.

[Perfil, experiencia y formación](../README.md) · [Catálogo completo](../CATALOGO.md)
