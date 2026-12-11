# Informe de la Práctica 6

**Comparativa de estrategias de búsqueda y base vectorial del reto**

Equipo 1 · Reto R1 · DevAssist · Curso de IA generativa, agentes y RAG · Sesión 6 · 11 de diciembre de 2026

## 1. Resumen

DevAssist es el asistente que ayuda al equipo de Desarrollo de Atlántica Logística a resolver dudas sobre la guía de estilo y la arquitectura de referencia, a revisar código y a proponer pruebas. Para que cite bien sus fuentes necesita una búsqueda que recupere el documento correcto. En esta práctica hemos medido seis configuraciones de búsqueda con 16 preguntas propias (14 con fuente y 2 sin ella) y hemos construido la búsqueda persistente del asistente sobre Chroma.

La configuración ganadora es la **búsqueda semántica con `embeddinggemma` sobre trozos por secciones**, con el código del documento antepuesto a cada trozo. Acierta las 14 preguntas con fuente en la primera posición (Hit@1 = Hit@3 = MRR@3 = 1,000). BM25 se queda en 0,714 de Hit@1 y la búsqueda híbrida con RRF en 0,786. Todos los fallos son de vocabulario, salvo uno de troceado que corrigió el prefijo con el código.

## 2. Objetivo y alcance

- Escribir un conjunto de preguntas de recuperación de DevAssist con su documento correcto.
- Comparar al menos cinco configuraciones con Hit@1, Hit@3, MRR, fallos y latencia.
- Diagnosticar cada fallo (vocabulario, troceado o pregunta ambigua) y decidir con datos.
- Implementar `buscar(pregunta, k)` con la configuración ganadora sobre una colección Chroma persistente, con filtros por metadatos y una prueba de humo.

## 3. Método

### 3.1 Corpus

Solo las cinco fuentes aprobadas en el ADR-002:

| Documento | Contenido |
| --- | --- |
| `02_politica_seguridad_informacion.md` | Seguridad de la información y clasificación |
| `03_politica_uso_ia.md` | Política de uso de IA |
| `04_guia_estilo_python.md` | Guía de estilo de Python |
| `05_arquitectura_referencia.md` | Arquitectura de referencia |
| `08_procedimiento_gestion_cambios.md` | Gestión de cambios |

### 3.2 Troceado

- **Por secciones** (ADR-001): 33 trozos, de 1.500 caracteres como máximo.
- **Tamaño fijo**: 30 trozos de 500 caracteres con 50 de solape.
- A todos los trozos se les antepone el código del documento (`Código del documento: ATL-…`), porque ese código solo aparece en la cabecera del fichero, que no se indexa.

### 3.3 Preguntas de evaluación

El fichero `evals/preguntas_recuperacion.jsonl` contiene 16 preguntas de los cuatro tipos exigidos:

| Tipo | Preguntas | Mínimo exigido |
| --- | --- | --- |
| Mismas palabras que el documento | P01–P05 | 5 |
| Parafraseadas | P06–P10 | 5 |
| Códigos, siglas o identificadores | P11–P14 | 3 |
| Sin fuente | P15–P16 | 2 |

Ejemplos: «¿Qué longitud máxima de línea usamos en Python?» (P01, mismas palabras), «¿Cómo organizo las carpetas de un microservicio nuevo?» (P07, parafraseada), «¿De qué trata ATL-ARQ-005?» (P14, código) y «¿Qué versión de Java usa Faro?» (P15, sin fuente). Las 14 preguntas con fuente cuentan en las métricas.

### 3.4 Métricas

El acierto se mide a nivel de documento. **Hit@1** es la proporción de preguntas cuyo primer resultado es el documento correcto, **Hit@3** la de las que lo tienen entre los tres primeros y **MRR@3** la media del inverso de la posición del primer trozo correcto entre los tres primeros (0 si no aparece). La **latencia** se mide con `medir` de la sesión 2: 3 repeticiones por pregunta, una consulta de calentamiento previa y el índice ya construido.

## 4. Resultados

| Configuración | Hit@1 | Hit@3 | MRR@3 | Fallos (pN = documento correcto en posición N) | Latencia media |
| --- | --: | --: | --: | --- | --: |
| BM25 (secciones) | 0,714 | 0,786 | 0,750 | P07, P08, P09, P14 (p2) | 0,1 ms |
| Semántica `embeddinggemma` (secciones) | **1,000** | **1,000** | **1,000** | — | 16,6 ms |
| Híbrida RRF k = 60 (secciones) | 0,786 | 0,857 | 0,810 | P07, P08 (p3), P09 | 16,5 ms |
| Semántica con trozos fijos de 500 caracteres | **1,000** | **1,000** | **1,000** | — | 16,4 ms |
| Variante: híbrida RRF k = 10 (secciones) | 0,786 | 0,857 | 0,810 | P07, P08 (p3), P09 | 16,8 ms |
| Control: semántica por secciones sin el código en el texto | 0,929 | 1,000 | 0,952 | P14 (p3) | 16,5 ms |

La variante propia cambia una sola cosa respecto a la híbrida de referencia: el `k` de RRF. La fila de control retira el prefijo con el código para medir cuánto aporta.

## 5. Análisis de fallos

| Pregunta | Falla en | Qué se recuperó | Diagnóstico |
| --- | --- | --- | --- |
| P07 «¿Cómo organizo las carpetas de un microservicio nuevo?» | BM25, híbridas | Introducción de la guía de estilo y política de seguridad | **Vocabulario.** «Carpetas» y «microservicio» no aparecen en el documento, que dice «estructura de un servicio», «dominio», «adaptadores». BM25 se agarra a «nuevo». |
| P08 «¿Dónde puedo guardar la contraseña de la base de datos…?» | BM25 (fuera del top-3), híbridas (p3) | Arquitectura › Estructura de un servicio, Principios | **Vocabulario.** El documento dice «credenciales» y «gestor de secretos». «Contraseña» no coincide con «contraseñas» porque BM25 no lematiza. |
| P09 «¿Cuánto código puedo tocar como máximo en una solicitud de integración?» | BM25, híbridas | Gestión de cambios (CAB, cambios con IA) | **Vocabulario, con un término engañoso.** La guía habla de «merge request» y «líneas cambiadas»; «solicitud» lleva a las «solicitudes de cambio» del procedimiento 08. |
| P14 «¿De qué trata ATL-ARQ-005?» | BM25 (p2) | Seguridad › Clasificación | **Vocabulario.** El código está en los 5 trozos del documento y pesa poco en el IDF; «trata» aparece en un solo trozo y pesa más. |
| P14 (control sin código) | Semántica sin prefijo (p3) | Política de IA › Objeto | **Troceado.** El código solo estaba en la cabecera, que no se indexa. Al anteponerlo a cada trozo sube a la posición 1. |

Ninguna pregunta falló por ambigüedad.

## 6. Discusión

1. **Los fallos léxicos son de vocabulario.** Las preguntas parafraseadas usan palabras que el documento no usa. El modelo de embeddings las relaciona y BM25 no.
2. **La fusión RRF empeora la semántica en este corpus.** BM25 falla en 4 de 14 preguntas y no acierta ninguna que la semántica no tenga. Al fusionar mete ruido y P07 y P09 salen del top-3. Con k = 10 el resultado es idéntico al de k = 60: con solo dos rankings y 33 trozos, cambiar `k` no altera el orden de los documentos que deciden el acierto.
3. **Secciones y trozos fijos empatan** a nivel de documento (1,000 en todo), de modo que esta métrica no los distingue.
4. **El prefijo con el código sí importa:** el MRR@3 pasa de 0,952 a 1,000 y P14 de la posición 3 a la 1.
5. **Preguntas sin fuente.** La similitud del primer resultado es 0,445 (P15) y 0,490 (P16). Las preguntas con fuente tienen un mínimo de 0,407 y una media de 0,496, así que un umbral de similitud no separa las que no tienen respuesta. El «no consta» lo tiene que resolver el prompt de generación, no el buscador.

## 7. Decisión

Configuración ganadora: **semántica con `embeddinggemma` sobre trozos por secciones, con el código del documento antepuesto**, en Chroma persistente.

- Es la mejor en recuperación y le saca 0,286 de Hit@1 a BM25 y 0,214 a las híbridas.
- Empata con los trozos fijos. Desempata el criterio del ADR-001: los trozos por secciones permiten citar el apartado de la norma, y los fijos cortan frases y mezclan apartados. **El ADR-001 se mantiene** y se le añade la revisión de la sesión 6.
- Se descartan las híbridas: cuestan lo mismo, porque la latencia la marca la llamada de embeddings, y recuperan peor.
- Coste aceptado: unos 16 ms por consulta frente a 0,1 ms de BM25, despreciable al lado de la generación con `granite4:micro`, que tarda varios segundos.

## 8. Implementación (Reto 2)

El módulo `rag/busqueda.py` ofrece `buscar(pregunta, k)` sobre una colección Chroma persistente:

- **Colección:** distancia coseno y `embedding_function=None`, con los vectores calculados por el cliente común. La similitud devuelta es 1 − distancia.
- **Indexación incremental:** `upsert` por lotes de 64. Cada trozo lleva una huella SHA-256 que incluye el modelo de embeddings, de modo que solo se recalculan los trozos nuevos o modificados, se borran los ids obsoletos y se reindexa si cambia `EMBED_MODEL`.
- **Filtros por metadatos:** `documento` (restringido a las cinco fuentes del ADR-002), `seccion` y cualquier metadato del front matter, por ejemplo `metadatos={"codigo": "ATL-DES-004"}` para revisar código solo contra la guía de estilo.
- **Validación de entradas:** pregunta vacía, `k` no válido o documento fuera del ámbito lanzan `ValueError`.
- **Pruebas** (`tests/test_busqueda.py`): una prueba de humo con modelo real comprueba que P07, P09 y P14 recuperan su documento entre los tres primeros (se activa con `CURSO_LLM_REAL=1`), y otras deterministas validan el conjunto de preguntas y la persistencia sin duplicados ni ids obsoletos.

## 9. Reproducibilidad

```
export CURSO_LLM_REAL=1
ollama pull embeddinggemma
python rag/busqueda.py
pytest tests/test_busqueda.py
```

La tabla de resultados se regenera con `python rag/busqueda.py` (función `comparar()`). Las cifras de BM25, el número de trozos y las pruebas deterministas se han vuelto a comprobar sin modelo y coinciden con este informe. Las cifras con embeddings y las latencias dependen de Ollama y del portátil.

## 10. Limitaciones

- El conjunto es pequeño: 14 preguntas con fuente. Un 1,000 puede ser optimista y conviene ampliarlo.
- La métrica es por documento. Si se mide por sección, o si entran fuentes sin estructura `##`, hay que repetir la comparativa.
- La variante propia (`k` de RRF) no cambió el resultado. Quedan por probar otro modelo de embeddings (`bge-m3`) y la reordenación con el LLM.
- El buscador no distingue las preguntas sin fuente por umbral de similitud.

## 11. Conclusiones

Para DevAssist, la búsqueda semántica por secciones con el código del documento antepuesto recupera el documento correcto en las 14 preguntas con fuente y mantiene las citas por apartado. BM25 y la fusión RRF no mejoran este resultado porque los fallos son de vocabulario. El siguiente paso es ampliar el conjunto de preguntas y medir por sección.

## Entregables

- `evals/preguntas_recuperacion.jsonl`
- `docs/comparativa_busqueda.md`
- `rag/busqueda.py` y `tests/test_busqueda.py`
- `docs/adr/ADR-001.md` (revisión de la sesión 6)
