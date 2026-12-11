# Comparativa de estrategias de búsqueda

## Alcance y conjunto de evaluación

Se evaluaron las 15 preguntas de `evals/preguntas_recuperacion.jsonl`, descartando las
dos preguntas sin fuente para calcular recuperación. Por tanto, los resultados
cuantitativos se calcularon sobre 13 preguntas relevantes:

- 5 preguntas con palabras iguales o muy próximas al documento.
- 5 preguntas parafraseadas o con sinónimos.
- 3 preguntas basadas en códigos, siglas o identificadores.

Se consideró acierto cuando el documento fuente aparecía dentro de los k primeros
resultados, y no únicamente si era el primer trozo. Las métricas se obtuvieron con
los mismos 13 casos para todas las configuraciones, de modo que la comparación no
depende de conjuntos distintos.

La métrica Hit@k representa la proporción de preguntas cuyo documento relevante
aparece entre los k resultados. Hit@1 exige que sea el primer resultado y Hit@3
permite consultar los tres primeros. MRR toma la posición del primer documento
relevante: aporta `1/rango` para cada pregunta y después calcula la media de todos
los casos. Por ejemplo, un documento relevante en el primer puesto contribuye con
`1.000`, en el segundo con `0.500` y en el tercero con `0.333`. Los fallos se
definen como documentos relevantes que no aparecen dentro del top k evaluado.

Las dos preguntas sin fuente se excluyen deliberadamente de estas métricas porque
no existe un documento correcto contra el que medir el acierto. Su función es
complementar el conjunto de abstención: una implementación robusta debe recuperar
evidencia suficiente o explicar que no consta, en lugar de inventar una respuesta.

## Resultados medidos

| Configuración | Hit@1 | Hit@3 | MRR | Fallos | Latencia media |
|---|---:|---:|---:|---|---:|
| BM25 | 0.462 | 0.846 | 0.641 | P07, P08 | 0.0002 s |
| Semántica (`embeddinggemma`) | 0.692 | 1.000 | 0.846 | — | 0.0737 s |
| Híbrida RRF k=60 | 0.538 | 1.000 | 0.756 | — | 0.0732 s |
| Semántica con trozos de 500 caracteres | 0.769 | 1.000 | 0.885 | — | 0.0706 s |
| Variante híbrida RRF k=10 con trozos de 500 caracteres | 0.538 | 1.000 | 0.756 | — | 0.0712 s |

## Configuración reproducible

Las pruebas compararon los documentos de `datos/atlantica/documentos` usando
`cargar_trozos()`. Para la configuración semántica se usó el modelo
`embeddinggemma` configurado en `EMBED_MODEL`, con trozos de 500 caracteres en
la variante correspondiente y con el índice persistente de Chroma en
`indices/chroma`. Las ejecuciones BM25 no llaman al servidor de embeddings y, por
tanto, no tienen ese coste de latencia.

La estrategia híbrida de referencia combina los resultados de BM25 y semántica
mediante Reciprocal Rank Fusion (RRF) con `k=60`. La variante propia repite RRF
con `k=10` sobre los mismos trozos de 500 caracteres. RRF suma `1/(k+posición)`
por cada ranking donde aparece un documento; la suma mayor ocupa el puesto
superior. Así, un documento encontrado por ambas estrategias recibe más soporte
que uno encontrado por una sola.

La latencia se mide desde la ejecución completa de cada consulta, no desde una
única llamada aislada. En las estrategias semánticas incluye la generación del
embedding de la pregunta. Para hacer la medición repetible conviene mantener
Ollama activo, cerrar procesos ajenos y ejecutar varias veces antes de publicar
comparaciones finales, ya que el primer arranque del modelo puede añadir una
sobrecarga distinta.

La latencia de recuperación se obtuvo como media de los tiempos individuales sobre
las 13 preguntas relevantes, incluyendo la llamada al modelo de embeddings para las
estrategias semánticas. Los tiempos pueden variar según el hardware y el servidor
Ollama; por ello las diferencias grandes de complejidad y no un centésimo aislado
son las que deben usarse para decidir.

## Diagnóstico de fallos

### P07: solicitud de modificación en producción

La pregunta parafraseada «¿Qué días puedo solicitar una modificación en producción?»
falló en BM25. El documento contiene el procedimiento y las ventanas de cambio, pero
la consulta usa «modificación» y «en producción» en vez de las palabras más específicas
«solicitudes», «cambios» y «martes». Es principalmente un **problema de vocabulario**:
BM25 no reconoce la relación semántica entre «modificación» y «cambio». Las
estrategias semánticas e híbridas sí cubrieron correctamente el documento.

### P08: resolución de una incidencia P1

BM25 tampoco recuperó esta pregunta en los primeros resultados. La consulta habla de
«incidente resuelto de prioridad uno», mientras que el documento usa «incidencia P1»
y «tiempo de resolución objetivo». El fallo es de vocabulario: el modelo léxico no
relaciona «resuelto» con «resolución» ni «incidente» con «incidencia», y el
identificador P1 no estaba literalizado en esta formulación.

### P12: versión del módulo postgres_gestionado

Esta pregunta fue corregida durante la revisión del conjunto de evaluación: el
identificador `FARO-142` pertenecía a un acta y no al catálogo de Terraform. P12
ahora pregunta por el módulo `postgres_gestionado`, que sí contiene su versión
`v3.1.0` en `07_catalogo_modulos_terraform.md`. Todas las estrategias semánticas
recuperan correctamente este documento dentro del top 3; por tanto, el código no
supone ningún fallo residual dentro del conjunto actual.

## Clasificación global de los fallos

En el conjunto final no aparecen fallos de troceado ni preguntas ambiguas. Los dos
fallos registrados en BM25 son principalmente de vocabulario: P07 usa sinónimos
como «modificación» y P08 usa «incidente resuelto» frente a «incidencia P1» y
«resolución». P12 fue corregida para que su código y su documento fuente fueran
consistentes y ya no introduce una ambigüedad artificial en la evaluación.

## Comparación cualitativa

BM25 es muy rápido y excelente para siglas y términos idénticos, pero obtiene el
peor Hit@1 (0.462) y MRR (0.641). La semántica base mejora claramente el desempeño
y alcanza Hit@3 1.000. Los fallos asociados a parafraseos muestran que BM25 solo
no distingue vocabulario equivalente.

Semántica con 500 caracteres e híbrida RRF k=60 alcanzan Hit@3 1.000 y no registran
fallos dentro del top 3. En el caso híbrido se combinan coincidencia léxica y
vecindad semántica. El tamaño k=10 obtiene las mismas puntuaciones de recuperación
que k=60 en esta muestra, por lo que no hay evidencia para afirmar que k=60 mejora
las métricas finales. k=60 toma más candidatos de entre los rankings antes de fusionar
y puede ser preferible si crece el conjunto o aparecen ambigüedades adicionales.

Los trozos de 500 caracteres mejoran la semántica respecto a los trozos de 1500
caracteres: suben Hit@1 de 0.692 a 0.769 y MRR de 0.846 a 0.885. Los fragmentos
más pequeños reducen contenido ajeno dentro de cada vector, evitando que varias
secciones distintas diluyan la señal semántica. Como contrapartida pueden separar
contexto útil y aumentan el costo de indexación.

## Decisión

Se elige **semántica con `embeddinggemma` y trozos de 500 caracteres** como
configuración ganadora para la base persistente. La elección se justifica por:

1. Mayor Hit@1 de todas las configuraciones: 0.769.
2. Mayor MRR: 0.885.
3. Hit@3 de 1.000, máximo alcanzado y claramente superior a BM25.
4. Base Chroma persistente compatible con una consulta semántica directa.
5. Coste de desarrollo y operación menor que una fusión híbrida persistente.

Los híbridos obtienen mejor Hit@3, pero el objetivo principal de esta práctica es
poner el documento correcto lo antes posible. Además, el resultado semántico ya
captura la mayoría de parafraseos. Como mejora posterior se recomienda incorporar
una segunda etapa híbrida o BM25 para códigos cuando P12 vuelva a aparecer en
producción.

### Riesgo residual y mitigación

Los identificadores siguen teniendo la limitación de que una búsqueda puramente
semántica puede no privilegiar una coincidencia exacta. Se mitiga con filtros de
metadatos por documento, indexación de códigos en el texto y, si aparece una
degradación recurrente en producción, una variante híbrida RRF k=60. Los filtros
no reemplazan un procedimiento de abstención: si ningún resultado supera el umbral
previsto, la respuesta debe indicar que no hay evidencia suficiente.

## Robustez de la implementación

La implementación persistente valida que la pregunta no esté vacía y que `k` sea
un entero positivo. Los filtros por documento, sección y metadatos se combinan
como condiciones Chroma; si no existe ninguna coincidencia, devuelve una lista
vacía sin llamar a la consulta vectorial. El índice elimina IDs obsoletos,
actualiza los fragmentos cuyo contenido cambia y reindexa todos los vectores si
se modifica el modelo de embeddings.

Las pruebas locales cubren también la integridad del conjunto dorado, la
actualización incremental y los filtros sin depender del servidor real. Las
pruebas marcadas `llm_real` mantienen la verificación con Ollama y documentos
persistentes como prueba de humo final.

## ADR relacionado

Esta decisión complementa a la arquitectura RAG e introduce una revisión del tamaño
de trozo y del buscador. Se registra formalmente en
`docs/adr/ADR-006.md`.
