# Comparativa de estrategias de búsqueda

## Alcance y conjunto de evaluación

Se evaluaron las 15 preguntas de `evals/preguntas_recuperacion.jsonl`, descartando las
dos preguntas sin fuente para calcular recuperación. Por tanto, los resultados
quantitativos se calcularon sobre 13 preguntas relevantes:

- 5 preguntas con palabras iguales o muy próximas al documento.
- 5 preguntas parafraseadas o con sinónimos.
- 3 preguntas basadas en códigos, siglas o identificadores.

Se consideró acierto cuando el documento fuente aparecía dentro de los k primeros
resultados, y no únicamente si era el primer trozo. Las métricas se obtuvieron con
los mismos 13 casos para todas las configuraciones, de modo que la comparación no
depende de conjuntos distintos.

## Resultados medidos

| Configuración | Hit@1 | Hit@3 | MRR | Fallos | Latencia media |
|---|---:|---:|---:|---|---:|
| BM25 | 0.538 | 0.846 | 0.679 | P07, P08 | 0.0002 s |
| Semántica (`embeddinggemma`) | 0.692 | 0.923 | 0.808 | P12 | 0.0735 s |
| Híbrida RRF k=60 | 0.615 | 1.000 | 0.795 | — | 0.0721 s |
| Semántica con trozos de 500 caracteres | 0.769 | 0.923 | 0.846 | P12 | 0.0707 s |
| Variante híbrida RRF k=10 con trozos de 500 caracteres | 0.615 | 1.000 | 0.795 | — | 0.0702 s |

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

### P12: activo FARO-142

Las dos configuraciones puramente semánticas fallaron al recuperar el catálogo en
los primeros 3 resultados. La consulta contiene el identificador exacto «FARO-142»,
pero el documento y sus fragmentos también pueden contener vocabulario de catálogo
más fuerte que ese identificador. En esta muestra el fallo es de **vocabulario exacto**
y de coincidencia de códigos, no una ambigüedad del usuario. Una estrategia híbrida
solucionó el caso porque BM25 conserva el valor exacto de siglas mientras que RRF
mantiene también candidatos semánticos.

## Comparación cualitativa

BM25 es muy rápido y excelente para siglas y términos idénticos, pero obtiene el
peor Hit@1 (0.538) y MRR (0.679). La semántica base mejora claramente el desempeño,
pero los fallos asociados a códigos muestran que el embedding solo no garantiza
coincidencia exacta.

Los híbridos son los únicos con Hit@3 1.000 y no registran fallos dentro del top 3.
Esto ocurre porque combinan coincidencia léxica y vecindad semántica. El tamaño k=10
obtiene los mismos resultados que k=60 en este conjunto, pero la configuración k=60
es más estable y tiene más candidatos antes de fusionar; no hay evidencia suficiente
en estos datos para preferir k=10.

Los trozos de 500 caracteres mejoran la semántica respecto a los trozos de 1500
caracteres: suben Hit@1 de 0.692 a 0.769 y MRR de 0.808 a 0.846. Los fragmentos
más pequeños reducen contenido ajeno dentro de cada vector, evitando que varias
secciones distintas diluyan la señal semántica. Como contrapartida pueden separar
contexto útil y aumentan el costo de indexación.

## Decisión

Se elige **semántica con `embeddinggemma` y trozos de 500 caracteres** como
configuración ganadora para la base persistente. La elección se justifica por:

1. Mayor Hit@1 de todas las configuraciones: 0.769.
2. Mayor MRR: 0.846.
3. Hit@3 de 0.923, próximo al máximo y claramente superior a BM25.
4. Base Chroma persistente compatible con una consulta semántica directa.
5. Coste de desarrollo y operación menor que una fusión híbrida persistente.

Los híbridos obtienen mejor Hit@3, pero el objetivo principal de esta práctica es
poner el documento correcto lo antes posible. Además, el resultado semántico ya
captura la mayoría de parafraseos. Como mejora posterior se recomienda incorporar
una segunda etapa híbrida o BM25 para códigos cuando P12 vuelva a aparecer en
producción.

### Riesgo residual y mitigación

P12 seguirá siendo el fallo conocido de esta decisión. Se mitiga con los filtros de
metadatos por documento, con indexación de códigos en el texto y, si la precisión
en producción no alcanza el objetivo, con una variante híbrida RRF k=60. Los filtros
permiten reducir candidatos, pero no reemplazan un procedimiento de
abstención: si ningún resultado supera el umbral previsto, la respuesta debe indicar
que no hay evidencia suficiente.

## ADR relacionado

Esta decisión complementa a la arquitectura RAG e introduce una revisión del tamaño
de trozo y del buscador. Se registra formalmente en
`docs/adr/ADR-006.md`.
