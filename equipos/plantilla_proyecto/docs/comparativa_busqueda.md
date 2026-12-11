# Comparativa de estrategias de búsqueda de DevAssist

## Alcance y método

- **Preguntas:** `evals/preguntas_recuperacion.jsonl`, 16 preguntas del reto DevAssist:
  5 con las mismas palabras que el documento (P01–P05), 5 parafraseadas (P06–P10),
  4 con códigos o identificadores (P11–P14: `ATL-DES-004`, `ATL-IA-003`, `calc_iva`,
  `ATL-ARQ-005`) y 2 sin fuente (P15–P16). Las 14 con fuente cuentan en las métricas.
- **Corpus:** solo las cinco fuentes aprobadas en el ADR-002: `02_politica_seguridad_informacion.md`,
  `03_politica_uso_ia.md`, `04_guia_estilo_python.md`, `05_arquitectura_referencia.md`
  y `08_procedimiento_gestion_cambios.md`.
- **Trozos:** 33 por secciones (ADR-001) y 30 de tamaño fijo (500 caracteres con 50 de solape).
  A todos se les antepone el código del front matter (`Código del documento: ATL-…`).
- **Métricas:** acierto a nivel de documento. Hit@1, Hit@3 y MRR@3 (la posición del primer trozo
  del documento correcto entre los 3 primeros; 0 si no aparece).
- **Latencia:** `medir` de la sesión 2 (`time.perf_counter`), 3 repeticiones por pregunta y
  una consulta de calentamiento previa. El índice está construido de antemano, así que se mide solo la consulta.
- **Modelo:** `embeddinggemma` en Ollama local.
- **Reproducir:** `python rag/busqueda.py` (función `comparar()`).

## Resultados

| Configuración | Hit@1 | Hit@3 | MRR@3 | Fallos (pN = documento correcto en posición N) | Latencia media |
| --- | ---: | ---: | ---: | --- | ---: |
| BM25 (secciones) | 0,714 | 0,786 | 0,750 | P07, P08, P09, P14 (p2) | 0,1 ms |
| Semántica `embeddinggemma` (secciones) | **1,000** | **1,000** | **1,000** | — | 16,6 ms |
| Híbrida RRF k = 60 (secciones) | 0,786 | 0,857 | 0,810 | P07, P08 (p3), P09 | 16,5 ms |
| Semántica con trozos fijos de 500 caracteres | **1,000** | **1,000** | **1,000** | — | 16,4 ms |
| Variante: híbrida RRF k = 10 (secciones) | 0,786 | 0,857 | 0,810 | P07, P08 (p3), P09 | 16,8 ms |
| Control: semántica por secciones sin el código en el texto | 0,929 | 1,000 | 0,952 | P14 (p3) | 16,5 ms |

La variante cambia una sola cosa respecto a la híbrida de referencia: el `k` de RRF. La fila de
control retira el prefijo con el código para medir cuánto aporta.

## Análisis de fallos

| Pregunta | Falla en | Qué se recuperó | Diagnóstico |
| --- | --- | --- | --- |
| P07 «¿Cómo organizo las carpetas de un microservicio nuevo?» | BM25, híbridas | Introducción de la guía de estilo y la política de seguridad | **Vocabulario.** «Carpetas» y «microservicio» no aparecen en el documento, que dice «estructura de un servicio», «dominio», «adaptadores». BM25 se agarra a «nuevo» («código Python nuevo»). |
| P08 «¿Dónde puedo guardar la contraseña de la base de datos…?» | BM25 (>3), híbridas (p3) | Arquitectura › Estructura de un servicio, Principios | **Vocabulario.** El documento dice «credenciales» y «gestor de secretos». «Contraseña» (singular) no coincide con «contraseñas» porque BM25 no hace lematización, y «base de datos» y «servicio» apuntan a la arquitectura. |
| P09 «¿Cuánto código puedo tocar como máximo en una solicitud de integración?» | BM25, híbridas | Gestión de cambios (CAB, cambios con IA) | **Vocabulario, con un término engañoso.** La guía habla de «merge request» y de «líneas cambiadas». «Solicitud» lleva a «solicitudes de cambio» del procedimiento 08. |
| P14 «¿De qué trata ATL-ARQ-005?» | BM25 (p2) | Seguridad › Clasificación | **Vocabulario.** El código está en los 5 trozos del documento y pesa poco en el IDF. «Trata» solo aparece en un trozo («se trata como Interno»), pesa más y pone ese trozo primero. |
| P14 (control sin código) | Semántica sin prefijo (p3) | Política de IA › Objeto | **Troceado.** El código solo está en el front matter, que no se indexa. Al anteponerlo a cada trozo, sube a la posición 1 (fila semántica por secciones). |

Conclusiones:

1. **Todos los fallos léxicos son de vocabulario.** Las preguntas parafraseadas usan palabras que
   el documento no usa. El modelo de embeddings las relaciona y BM25 no.
2. **La fusión RRF empeora la semántica en este corpus.** BM25 falla en 4 de 14 y no aporta ningún
   acierto que la semántica no tenga. Al fusionar, mete ruido y P07 y P09 salen del top-3.
   Con k = 10 el resultado es idéntico al de k = 60. Con solo 2 rankings y 33 trozos, cambiar
   k no altera el orden de los documentos que deciden el acierto.
3. **Troceado por secciones y troceado fijo de 500 caracteres empatan** a nivel de documento
   (1,000 en todo). La métrica no distingue entre los dos.
4. **Incluir el código del front matter sí cambia el resultado:** MRR de 0,952 a 1,000 y P14 de la posición 3 a la 1.
5. **Preguntas sin fuente.** La similitud del primer resultado es de 0,445 (P15) y 0,490 (P16).
   Las preguntas con fuente tienen un mínimo de 0,407 y una media de 0,496, así que un umbral de
   similitud no separa las que no tienen respuesta. El «no consta» lo tiene que resolver el prompt
   de generación (sistema_v2), no el buscador.

## Decisión

Configuración ganadora: **semántica con `embeddinggemma` sobre trozos por secciones, con el código del
documento antepuesto**, en Chroma persistente (`rag/busqueda.py`, función `buscar`).

- Es la mejor en recuperación (1,000 en Hit@1, Hit@3 y MRR@3). Le saca 0,286 de Hit@1 a BM25 y 0,214 a las híbridas.
- Empata con los trozos fijos de 500 caracteres. Desempata el criterio del ADR-001: los trozos
  por secciones permiten citar el apartado de la norma («04_guia_estilo_python.md › 4. Importes…»),
  y los fijos cortan frases y mezclan apartados. **El ADR-001 se mantiene** y se añade la revisión de la sesión 6.
- Se descartan las híbridas: cuestan lo mismo (la latencia la marca la llamada de embeddings,
  unos 16 ms) y recuperan peor.
- Coste aceptado: unos 16 ms por consulta frente a 0,1 ms de BM25. Es despreciable al lado de la
  generación con `granite4:micro`, que tarda varios segundos.

Filtros disponibles en `buscar`: `documento` (restringido a las fuentes del ADR-002), `seccion`
y cualquier metadato del front matter, por ejemplo `metadatos={"codigo": "ATL-DES-004"}` para
revisar código solo contra la guía de estilo.

Limitaciones: el conjunto es pequeño (14 preguntas con fuente) y la métrica es por documento.
Si se mide por sección, o si entran fuentes sin estructura `##`, habrá que repetir la comparativa.
