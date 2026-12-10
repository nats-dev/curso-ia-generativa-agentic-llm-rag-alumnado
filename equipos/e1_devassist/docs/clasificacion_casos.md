# Clasificación de casos de uso · Ámbito de desarrollo de software

**Equipo 1 · Reto R1 · DevAssist**

Hemos aplicado a cada caso las cinco preguntas del apartado 1.4:
1. ¿Se puede escribir la regla?
2. ¿Hay datos históricos con la respuesta correcta?
3. ¿La entrada o la salida es lenguaje abierto?
4. ¿Hay que actuar sobre sistemas?
5. ¿Qué pasa si se equivoca?

Usamos los paradigmas del ejercicio 1: `reglas_optimizacion`, `ml_supervisado`, `ml_no_supervisado`, `deep_learning_vision`, `ia_generativa` y `agente`.

## Casos

| Id | Caso de uso |
| --- | --- |
| D1 | Comprobar en cada *pull request* que el código Python cumple la guía de estilo ATL-DES-004 (nombres, longitud de línea, *docstrings*, tipado) y bloquear la integración si no la cumple. |
| D2 | Responder a las dudas de los desarrolladores sobre la guía de estilo y la arquitectura de referencia, citando el apartado del documento del que sale la respuesta. |
| D3 | Generar pruebas unitarias para el módulo heredado `tarifas` a partir de sus reglas de negocio documentadas, ejecutarlas en un directorio aislado y entregar las que pasan. |
| D4 | Predecir qué *pull requests* tienen más probabilidad de causar una incidencia en producción a partir del histórico de cambios (tamaño, ficheros tocados, autor, incidencias asociadas). |
| D5 | Agrupar por similitud los miles de errores que aparecen en los registros (*logs*) de Faro para descubrir familias de fallos que nadie ha catalogado. |
| D6 | Refactorizar automáticamente `tarifas/calculo.py` para que cumpla la guía y abrir el *pull request* con el cambio. |

## Ficha de clasificación

| Caso | Paradigma | Tipo de modelo | Justificación (datos, coste y riesgo) | Riesgo si se equivoca | ¿Supervisión humana? |
| --- | --- | --- | --- | --- | --- |
| D1 | `reglas_optimizacion` | Analizador estático (*linter*) con reglas, como nuestra herramienta `comprobar_estilo` | La regla se puede escribir: la guía es un conjunto de normas comprobables. No necesita datos de entrenamiento, cuesta casi nada por ejecución y siempre da el mismo resultado ante el mismo código. Un LLM aquí sería más caro y menos fiable. | **Bajo.** Un falso positivo bloquea un PR, pero el desarrollador ve qué regla falla y lo corrige o la desactiva justificándolo. | **No.** El resultado es determinista y explicable. |
| D2 | `ia_generativa` | LLM con RAG sobre la guía de estilo y la arquitectura de referencia | La pregunta y la respuesta son lenguaje abierto, y el conocimiento está en documentos internos que el modelo no conoce. Por eso hace falta recuperarlos (RAG). No hay datos etiquetados, pero sí documentos. El coste por consulta es moderado con un modelo local. | **Medio.** Si se inventa una norma, el código se escribe mal y se rechaza en la revisión. Se mitiga obligando a citar la fuente y a abstenerse si no la encuentra. | **No** en cada respuesta, porque es informativa y lleva cita verificable. Sí hay que revisar una muestra periódicamente. |
| D3 | `agente` | LLM + herramientas (`leer_fichero`, `ejecutar_pruebas`, `calcular_tarifa`) | Redactar pruebas a partir de reglas escritas en lenguaje natural es una tarea generativa. Además, para saber si una prueba es útil hay que **ejecutarla**. El valor esperado lo calcula `calcular_tarifa`, nunca el LLM, porque un LLM no calcula de forma fiable. | **Medio.** Una prueba mal escrita da falsa confianza o «congela» un error de la lógica actual como si fuera correcto. | **Sí.** Una persona revisa las pruebas antes de incorporarlas al repositorio. Ejecutar código es una acción con efectos, aunque sea en un entorno aislado. |
| D4 | `ml_supervisado` | Clasificación binaria (por ejemplo, *gradient boosting*) sobre datos tabulares | Hay histórico con la respuesta correcta: sabemos qué PR provocaron incidencias. La salida es una categoría o probabilidad, no lenguaje, así que un LLM no aporta nada y costaría más. Es barato de entrenar y de ejecutar. | **Medio.** Un falso negativo deja pasar un PR arriesgado sin revisión extra. Un falso positivo hace perder tiempo de revisión. También existe el riesgo de sesgo contra autores concretos. | **Sí.** El modelo solo prioriza la revisión; no aprueba ni bloquea nada. Hay que vigilar que no penalice a personas. |
| D5 | `ml_no_supervisado` | Agrupamiento (*clustering*) de los mensajes de error, previamente convertidos en vectores (*embeddings*) | No hay etiquetas: precisamente queremos descubrir las categorías. El volumen es alto, así que se necesita algo barato y escalable. Un LLM puede ayudar después a poner nombre a cada grupo, pero agrupar es tarea de clustering. | **Bajo.** Es exploratorio: un grupo mal formado solo hace perder algo de tiempo de análisis. | **No** para agrupar. Sí al convertir un grupo en una incidencia o en una prioridad. |
| D6 | `agente` | LLM + herramientas (leer, modificar, ejecutar pruebas, abrir PR) | Exige entender y reescribir código, que es tarea generativa, y actuar sobre el repositorio, así que es un agente. Pero el código toca el **precio que se cobra al cliente**: necesita una red de pruebas previa (caso D3) que garantice que el comportamiento no cambia. | **Alto.** Un error silencioso cambia lo que se factura a clientes reales. Tiene impacto económico, contractual y reputacional. | **Sí, obligatoria.** El agente solo **propone** el PR. Una persona lo revisa y lo aprueba, las pruebas de regresión deben pasar y el agente no tiene permisos de integración. |

### Resumen por paradigma

| Paradigma | Casos |
| --- | --- |
| `reglas_optimizacion` | 1 (D1) |
| `ml_supervisado` | 1 (D4) |
| `ml_no_supervisado` | 1 (D5) |
| `deep_learning_vision` | 0 |
| `ia_generativa` | 1 (D2) |
| `agente` | 2 (D3, D6) |

**Qué aprendemos para DevAssist.** Nuestro asistente es la suma de D1, D2, D3 y, como objetivo, D6. Cada pieza usa el paradigma que le corresponde:
- Las reglas deterministas comprueban el estilo.
- El RAG responde las dudas.
- El agente con herramientas genera y ejecuta pruebas.
- La supervisión humana aumenta a medida que crece el riesgo.

El LLM nunca decide si el código cumple la guía ni calcula una tarifa: llama a las funciones que lo hacen.

## Discrepancias con el modelo

**Configuración:** modelo `granite4:micro` en Ollama local, temperatura 0, salida estructurada validada con Pydantic (`clasificar_casos_reto.py`, misma técnica que el ejercicio 2).

| Caso | Equipo | Modelo | ¿Coincide? | Quién tiene razón y por qué |
| --- | --- | --- | --- | --- |
| D1 | `reglas_optimizacion` | `reglas_optimizacion` (linter) | Sí | Ambos. El modelo reconoce que basta con un linter, sin aprendizaje. |
| D2 | `ia_generativa` | `ml_no_supervisado` (clustering) | **No** | **El equipo.** La justificación del modelo habla de «mejorar la eficiencia de las rutas de entrega», que no tiene nada que ver con el caso. Es una alucinación: se ha dejado arrastrar por «empresa de logística» del prompt y no por el caso. Responder dudas con citas es lenguaje abierto sobre documentos internos, es decir, LLM con RAG. |
| D3 | `agente` | `ml_no_supervisado` (clustering) | **No** | **El equipo.** No hay nada que agrupar: hay que *generar* pruebas a partir de texto y *ejecutarlas*. El modelo justifica a posteriori una etiqueta que no encaja («agrupar y validar las pruebas»). |
| D4 | `ml_supervisado` | `ml_supervisado` (regresión logística) | Sí | Ambos. Además, el modelo afina el tipo: la regresión logística es una buena línea base para una clasificación binaria con datos tabulares. |
| D5 | `ml_no_supervisado` | `ml_no_supervisado` (clustering) | Sí | Ambos. Datos sin etiquetar en los que hay que descubrir grupos. |
| D6 | `agente` | `reglas_optimizacion` (automatizado) | **No** | **Discrepancia razonable, pero nos quedamos con `agente`.** El modelo acierta en algo: parte del cumplimiento de estilo se corrige con herramientas deterministas (formateadores como `black` o `ruff --fix`). Pero el caso pide *refactorizar* la lógica de tarifas y *abrir un PR*, es decir, entender código, reescribirlo y actuar sobre el repositorio. Eso no lo hace una regla. |

**Coincidencia:** 3 de 6 (50,0 %).

### Hipótesis previas frente a resultado

Las hipótesis se escribieron antes de ejecutar el modelo:

| Hipótesis | ¿Se cumplió? |
| --- | --- |
| D1: el modelo propondría IA generativa por «sesgo generativo» | **No.** Eligió reglas. El sesgo esperado no apareció cuando el caso dice explícitamente «cumple la guía». |
| D3 y D6: confundiría `agente` con `ia_generativa` | **Sí y no.** Falló en los dos, pero hacia paradigmas distintos de los previstos (clustering y reglas). No supo ver que el caso pide **actuar** sobre sistemas. |
| D4: propondría un LLM para valorar el riesgo del PR | **No.** Acertó y además concretó el modelo. |
| D5: dudaría entre clustering e IA generativa | **No.** Acertó sin dudar. |

### Análisis

Los tres fallos son de naturaleza distinta, y eso es lo más útil de la comparación:

- **D2 es un fallo de comprensión (alucinación).** La justificación habla de rutas de entrega, algo que el caso no menciona. El modelo ha respondido al contexto general del prompt («empresa de logística») y no al caso concreto. Es el mismo problema que el RAG intenta evitar en DevAssist: un modelo pequeño, sin anclaje, rellena huecos con lo que le parece plausible.
- **D3 es un fallo de criterio.** El modelo elige una etiqueta que no encaja y después la justifica. La salida estructurada garantiza que el JSON es válido, **pero no que el contenido sea correcto**. Pydantic valida la forma, no el razonamiento.
- **D6 es un desacuerdo legítimo.** El modelo ve una parte real del problema (el estilo se puede arreglar con reglas), pero ignora la acción sobre el repositorio y el riesgo de tocar el cálculo de precios.

Patrón común: el modelo **acierta en los casos de ML clásico** (D1, D4 y D5), donde las palabras del caso («sin etiquetas», «predecir», «histórico») apuntan directamente al paradigma. **Falla en los casos que implican lenguaje o acción** (D2, D3 y D6), justo los que más nos importan en DevAssist. En ninguno de sus fallos tiene en cuenta el coste ni el riesgo, que son las variables que deciden el paradigma en una consultora.

### ¿Nos fiaríamos del modelo para clasificar casos en un proyecto?

**No como decisor; sí como segunda opinión.** Con un 50 % de coincidencia y una alucinación evidente, un `granite4:micro` no puede clasificar solo. Aun así, la comparación aporta valor: D6 nos ha obligado a matizar que parte del caso se resuelve con herramientas deterministas. Para DevAssist sacamos tres conclusiones:
1. Anclar las respuestas en documentos (RAG) y exigir citas.
2. No confiar en que un JSON válido sea un JSON correcto: hace falta evaluar el contenido con un conjunto dorado.
3. Mantener la supervisión humana en las decisiones con efectos.
