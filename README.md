# Jose Gabriel Orosco Jiménez

**Experto en Riesgo Financiero: crédito, validación de modelos y regulación | Ciencia de Datos | Innovación Financiera | Economía**
Bogotá, Colombia · Español (nativo) · Inglés (B1) · [LinkedIn](https://www.linkedin.com/in/jose-gabriel-orosco0386/)

Construyo modelos y dirijo iniciativas financieras con datos y análisis cuantitativo, de principio a fin. En Bold.co lidero el esquema regulatorio, el visto bueno de los reportes y los controles de cartera y portafolio, y gestiono el backtesting de los modelos de provisiones bajo SFC, NIIF 9 y SIAR; con esos controles, un cierre que tomaba una semana se hace en un día. En KPMG validé modelos de riesgo financiero y de derivados con código propio, y trabajé en liquidez y ALM, riesgo operacional, SARLAFT, riesgo tecnológico y apetito al riesgo. Fundé y dirigí Axioma Capital & Credit y presidí Colombia Risk, orquestando equipos, iniciativas y procesos. Soy economista y profesional en Innovación y Economía de Datos, y desde 2022 sostengo una agenda propia de investigación sobre cómo medir y anticipar el riesgo financiero en Colombia.

Este repositorio es la evidencia técnica de ese trabajo: proyectos con datos oficiales, código reproducible, pruebas automáticas y límites declarados.

## Riesgo: qué resuelvo y dónde verlo

Cada fila enlaza un trabajo de este repositorio con su resultado principal. Los cálculos parten de datos públicos y se pueden reproducir; los límites de cada uno están en su ficha.

| Pregunta de riesgo | Resultado | Trabajo |
|---|---|---|
| **Deterioro de cartera.** ¿Qué explicó el ciclo de consumo de 2023–2024? | El ICV 90+ pasó de 2,30% a 4,77%. El alza vino de la calidad dentro de cada producto, no de la mezcla: libre inversión y tarjeta aportan el 81%. | [Estrés y apetito de riesgo](00-proyectos-insignia/01-riesgo-estres-consumo) |
| **Alerta temprana.** ¿Qué señal se adelanta a la mora 90+? | La mora de 31–60 días de cada entidad, con un trimestre de ventaja (panel de 42 entidades, t = 6,9). | [Estrés y apetito de riesgo](00-proyectos-insignia/01-riesgo-estres-consumo) |
| **Riesgo de modelo.** ¿El modelo de estrés sirve para fijar límites? | No: 8 hallazgos, 4 de severidad alta. La versión corregida baja el error fuera de tiempo de 224 a 73 pb y queda aprobada con condiciones. | [Validación independiente](00-proyectos-insignia/02-validacion-modelo-satelite) |
| **Intervención temprana.** ¿Basta un corte de puntaje para decidir a quién contactar? | No: priorizar por pérdida esperada vale 65% más que el mejor corte en 7.500 clientes de prueba, bajo supuestos declarados de costo y efectividad (tarjetas de Taiwán, 2005). | [Del scorecard a la decisión](03-financial-risk/01-credit-risk/credit-risk-products/scorecard-logistico-woe/observed-uci350/decision) |
| **Provisiones NIIF 9.** ¿Qué permite medir la evidencia pública y qué exige una ECL? | Monitoreo de mora con 1.237 registros oficiales en 18 cortes conciliados, separado del motor de ECL, que requiere datos por contrato. | [IFRS 9 con evidencia pública](03-financial-risk/01-credit-risk/credit-risk-products/ifrs9-investigacion-cuantitativa) |
| **Liquidez.** ¿Qué holgura reportaban las entidades vigiladas? | A diciembre de 2022, 44 entidades con IRL mediano de 213,1% y ninguna bajo el mínimo de 100%. | [IRL oficial de la SFC](03-financial-risk/03-market-liquidity-research/03-liquidez-estocastica/observed-sfc-irl) |
| **Mercado.** ¿El VaR al 99% cubre los choques de tasa observados? | 2 excepciones frente a 2,14 esperadas en 214 días fuera de tiempo, sobre una exposición proxy al Tesoro a 10 años; la muestra es corta para concluir sobre la cola. | [Backtesting de Kupiec y Christoffersen](03-financial-risk/02-market-and-model-risk/backtesting-var-kupiec-christoffersen) |

El recorrido completo por tipo de riesgo está en el [catálogo](CATALOGO.md#riesgo-financiero-por-tipo-de-riesgo).

## Áreas de interés

Abordo varios temas de manera disciplinar, combinando economía, finanzas, estadística, ciencia de datos y regulación, con un propósito aplicado: que el trabajo se pueda ejecutar dentro de las entidades. Cada área tiene un proyecto insignia que muestra cómo se llevaría a la práctica.

| Área | Enfoque | Entidades donde se ejecuta | Proyecto insignia |
|---|---|---|---|
| **Riesgo y crédito** | Gestión de cartera, provisiones, pruebas de estrés, apetito de riesgo y gobierno regulatorio | Fintech de crédito y pagos, bancos y financieras vigiladas por la SFC, cooperativas, consultoría y auditoría de riesgo | [Estrés y apetito de riesgo en consumo](00-proyectos-insignia/01-riesgo-estres-consumo) |
| **Estrategia, capital y finanzas** | Casos de inversión, economía unitaria, fondeo, capital y crecimiento de negocios financieros | Fintech y startups de datos o riesgo, unidades de innovación de entidades financieras, venture studios | [Caso de inversión en crédito digital](00-proyectos-insignia/03-caso-negocio-credito-digital) |
| **Quant y riesgo técnico** | Modelos cuantitativos de riesgo, validación, riesgo de modelo y analítica | Bancos, fintech, firmas de validación de modelos, aseguradoras, gestores de activos | [Validación independiente de un modelo satélite](00-proyectos-insignia/02-validacion-modelo-satelite) |
| **Investigación académica** | Inferencia causal, econometría, economía de datos y finanzas cuantitativas | Universidades y programas de investigación | [¿Raciona crédito el techo de usura?](00-proyectos-insignia/04-usura-racionamiento-credito) |

## Experiencia

**Bold.co** — Business Analyst, Credit Risk · *abril 2026 – presente*
- Liderazgo del esquema regulatorio y del visto bueno de reportes, y de los controles de cartera y portafolio; con esos controles, el cierre pasó de una semana a un día.
- Backtesting y análisis de los modelos de provisiones bajo SFC, NIIF 9 y SIAR (PD, LGD, EAD).
- Monitoreo de la cartera completa para anticipar deterioro y sustentar decisiones de originación y cobranza; evaluación del poder predictivo de los scores.
- Automatización de validaciones y alertas con herramientas analíticas y agentes (N8N, LLM); apoyo en estructura y asignación de capital.

**KPMG Advisory, Tax & Legal** — Financial Risk Management Analyst · *septiembre 2025 – abril 2026* · Intern · *diciembre 2024 – junio 2025*
- Código de validación de modelos de riesgo financiero y de derivados, modelos de regresión y automatización de procesos de validación.
- Pruebas de estrés, análisis de sensibilidad y escenarios macrofinancieros, con riesgo climático y ASG.
- Auditoría y consultoría en liquidez y ALM (IRL, LCR, NSFR, IRRBB), riesgo operacional (SARO), cumplimiento (SARLAFT), riesgo tecnológico (SARTEC) y marco de apetito al riesgo (RAF).

**[Axioma Capital & Credit](https://axiomafund.com)** — CEO y Fundador · *junio 2025 – abril 2026*
- Fundación y dirección de la compañía con un equipo: producto y arquitectura de una plataforma de analítica de riesgo y datos públicos para Colombia.

**[Colombia Risk](https://colombiarisk.com)** — Fundador y Presidente · *junio 2023 – abril 2026*
- Red de cooperación técnica, académica, privada y pública, con Axioma como partner fundador; documentos de trabajo sobre teoría de juegos y diseño de mecanismos aplicados a crédito, scoring e inclusión financiera.

**Innovación Financiera y Data Science** — Consultor independiente e investigador · *junio 2022 – diciembre 2025*
- Agenda de investigación propia sobre riesgo financiero, macroeconomía y datos, de la formulación teórica a la implementación computacional; paneles reproducibles de cartera, macroeconomía y clima municipal desde fuentes públicas.

**Universidad Sergio Arboleda** — Investigador del Laboratorio de Análisis y Pronósticos Económicos y Monitor Académico · *2022 – diciembre 2025*
- Investigación aplicada en pronósticos y análisis macroeconómico; sesiones de refuerzo en econometría y programación para ciencia de datos.

## Conocimientos

| Área | Temas | Dónde verlo aquí |
|---|---|---|
| Riesgo de crédito | PD, LGD, EAD, scoring, provisiones, cosechas y roll rates, pruebas de estrés, apetito de riesgo; SFC, NIIF 9, SIAR | [Estrés y apetito en consumo](00-proyectos-insignia/01-riesgo-estres-consumo) · [IFRS 9](03-financial-risk/01-credit-risk/credit-risk-products/ifrs9-investigacion-cuantitativa) · [Scorecard](03-financial-risk/01-credit-risk/credit-risk-products/scorecard-logistico-woe) |
| Riesgo de modelo y validación | Backtesting, pruebas fuera de muestra, modelos retadores, estabilidad, diagnóstico, hallazgos y remediación | [Validación independiente](00-proyectos-insignia/02-validacion-modelo-satelite) · [Gini, calibración y PSI](03-financial-risk/02-market-and-model-risk/validacion-de-modelo-psi-gini) |
| Riesgo de mercado y derivados | VaR y Expected Shortfall, backtesting de Kupiec y Christoffersen, GARCH, valoración | [VaR y ES](03-financial-risk/02-market-and-model-risk/var-es-tres-metodos) · [Plataforma C++17](04-quant-strategy-and-products/risk-engines) |
| Liquidez, ALM y capital | IRL, LCR, NSFR, IRRBB, ICAAP, RAROC, asignación de capital | [Capital y ALM](03-financial-risk/05-enterprise-risk-advisory/02-capital-alm) · [RAROC](03-financial-risk/01-credit-risk/credit-portfolio-strategy/asignacion-de-capital-raroc) |
| Riesgos no financieros y cumplimiento | SARO, SARC, SARM, SARL, SARLAFT, SAGRILAFT, SARTEC, SOX, fraude y control interno | [Advisory de riesgo empresarial](03-financial-risk/05-enterprise-risk-advisory) |
| Estrategia y finanzas | Casos de inversión, economía unitaria, fondeo, escala y capital, venture capital, portafolios | [Caso de crédito digital](00-proyectos-insignia/03-caso-negocio-credito-digital) · [Venture capital](06-strategy-innovation-and-leadership/venture-capital) |
| Economía e inferencia causal | Econometría, diferencias en diferencias, estudios de eventos, variables instrumentales, series de tiempo, macrofinanzas | [Techo de usura](00-proyectos-insignia/04-usura-racionamiento-credito) · [Econometría](01-economics-and-econometrics/04-econometrics) |
| Datos e IA | Paneles reproducibles desde fuentes oficiales, machine learning, deep learning, RAG, agentes, N8N | [Capa de datos oficiales](00-proyectos-insignia/datos) · [Plataforma de datos de riesgo](05-artificial-intelligence-and-computational-systems/data-engineering/risk-data-platform) |

**Lenguajes y herramientas.** Python, R, SQL, C, C++, Julia, MATLAB · scikit-learn, TensorFlow, PyTorch, statsmodels, Spark, Dynare, GAMS · Power BI, Excel, AWS, Google Cloud, Git.

## Formación, investigación y certificaciones

- **Universidad Sergio Arboleda.** Pregrado en Economía, énfasis en Finanzas Privadas (2021–2026). Pregrado en Innovación y Economía de Datos, énfasis en Advanced AI and Data Analytics (2021–2025, grado en diciembre de 2025).
- **Pontificia Universidad Javeriana.** Diplomado en Programación y Codificación (2020–2021).
- **Publicación.** Cárdenas García, F., Izquierdo Llanes, G. y Orosco Jiménez, J. G. (2025). [Estimación de la incertidumbre en Ecopetrol: aplicación de PNL y modelos BERT para la caracterización empresarial](https://revistasumadenegocios.konradlorenz.edu.co/vol16-num-35-2025-estimacion-de-la-incertidumbre-en-ecopetrol-aplicacion-de-pnl-y-modelos-bert-para-la-caracterizacion-empresarial/). *Suma de Negocios*, 16(35), 140–156.
- **Otros trabajos.** [Working papers en SSRN](https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id=12423708) · [Documentos de trabajo en Colombia Risk](https://colombiarisk.com/conocimiento/#tecnico)
- **Certificaciones.** Quantitative Research Job Simulation, JPMorgan Chase & Co. / Forage (2023) · Fundamentos profesionales del análisis de datos, Microsoft (2023) · Estadística avanzada (2023) · Python esencial y avanzado (2021–2023) · SQL Server 2022 para desarrolladores (2023).

## Proyectos insignia

Cuatro proyectos construidos sobre la misma [capa de datos oficiales](00-proyectos-insignia/datos) (SFC, Banco de la República y DANE), cada uno pensado para una decisión real. Ver la [presentación del conjunto](00-proyectos-insignia).

| Proyecto | La decisión que informa |
|---|---|
| [01 · Estrés macro y apetito de riesgo en consumo](00-proyectos-insignia/01-riesgo-estres-consumo) | Qué explicó el deterioro de 2023–2024, qué lo anticipaba, cuánto costaría un nuevo ciclo y qué límites fijar por producto. |
| [02 · Validación independiente del modelo satélite](00-proyectos-insignia/02-validacion-modelo-satelite) | Si ese modelo puede usarse para estrés y límites: pruebas fuera de muestra, retadores, estabilidad, hallazgos con severidad y un modelo remediado. |
| [03 · Caso de inversión en crédito digital de consumo](00-proyectos-insignia/03-caso-negocio-credito-digital) | Si conviene entrar, con qué producto, qué fondeo, a qué escala y con cuánto capital. |
| [04 · ¿Raciona crédito el techo de usura?](00-proyectos-insignia/04-usura-racionamiento-credito) | Evidencia causal sobre una regla de política: amontonamiento bajo el techo y estudio de eventos con falsación. |

## Por dónde empezar

Los trabajos principales para cada perfil profesional. El catálogo completo está más abajo.

| Perfil | Trabajos principales |
|---|---|
| **Riesgo de crédito y dirección de riesgo** | [Estrés y apetito de riesgo en consumo](00-proyectos-insignia/01-riesgo-estres-consumo) · [IFRS 9 con evidencia pública](03-financial-risk/01-credit-risk/credit-risk-products/ifrs9-investigacion-cuantitativa) ([brief](output/pdf/ifrs9-ecl-executive-brief.pdf)) · [Pérdida esperada PD, LGD, EAD](03-financial-risk/01-credit-risk/credit-risk-products/perdida-esperada-pd-lgd-ead) · [Scorecard logístico WoE/IV](03-financial-risk/01-credit-risk/credit-risk-products/scorecard-logistico-woe) · [Matrices de transición y roll rates](03-financial-risk/01-credit-risk/credit-risk-products/matrices-de-transicion-roll-rates) · [Plataforma de datos de riesgo](05-artificial-intelligence-and-computational-systems/data-engineering/risk-data-platform) ([brief](output/pdf/risk-data-platform-executive-brief.pdf)) |
| **Estrategia, capital y finanzas** | [Caso de inversión en crédito digital](00-proyectos-insignia/03-caso-negocio-credito-digital) · [Venture capital: cap table, cohortes LTV/CAC, fondo, DCF](06-strategy-innovation-and-leadership/venture-capital) · [Gestión de portafolios](04-quant-strategy-and-products/asset-management) · [Capital, tesorería y ALM: ICAAP, ILAAP, asignación de Euler](03-financial-risk/05-enterprise-risk-advisory/02-capital-alm) · [Asignación de cartera por RAROC](03-financial-risk/01-credit-risk/credit-portfolio-strategy/asignacion-de-capital-raroc) |
| **Quant, riesgo de modelos y validación** | [Validación independiente del modelo satélite](00-proyectos-insignia/02-validacion-modelo-satelite) · [VaR y Expected Shortfall con tres métodos](03-financial-risk/02-market-and-model-risk/var-es-tres-metodos) ([brief](output/pdf/var-es-official-application-brief.pdf)) · [Backtesting Kupiec y Christoffersen](03-financial-risk/02-market-and-model-risk/backtesting-var-kupiec-christoffersen) · [Validación de modelo: Gini, calibración, PSI](03-financial-risk/02-market-and-model-risk/validacion-de-modelo-psi-gini) · [Pérdidas con cópula gaussiana](03-financial-risk/01-credit-risk/credit-portfolio-strategy/copula-gaussiana-perdidas) · [Plataforma de riesgo en C++17](04-quant-strategy-and-products/risk-engines) |
| **Investigación académica** | [Techo de usura y racionamiento de crédito](00-proyectos-insignia/04-usura-racionamiento-credito) · [Econometría: DiD, IV, RDD, panel, cuantílica](01-economics-and-econometrics/04-econometrics) · [Congelamiento endógeno del crédito](01-economics-and-econometrics/03-game-theory/01-endogenous-credit-freeze) · [Macrofinanzas: riesgo soberano, liquidez y ciclo de crédito](01-economics-and-econometrics/05-macrofinance) · [Inflación y actividad observadas (IPC e ISE)](01-economics-and-econometrics/01-macroeconomics/03-inflation-expectations-phillips) |

## Catálogo completo

El inventario de laboratorios, las aplicaciones con datos observados, los casos ejecutivos y las instrucciones para reproducir todo están en el [catálogo técnico](CATALOGO.md).
