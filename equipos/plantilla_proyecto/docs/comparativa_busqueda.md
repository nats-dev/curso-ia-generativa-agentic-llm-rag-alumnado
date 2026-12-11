# Comparativa de estrategias de búsqueda de DevAssist

## Alcance

El conjunto dorado está en `evals/preguntas_recuperacion.jsonl`. Incluye 15
preguntas: 5 con palabras iguales, 5 parafraseadas, 3 con códigos o siglas y 2
sin fuente. Solo se incluyen las 13 preguntas con fuente en las métricas.
Las únicas fuentes indexadas son las cinco aprobadas por el ADR-002:

- `02_politica_seguridad_informacion.md`
- `03_politica_uso_ia.md`
- `04_guia_estilo_python.md`
- `05_arquitectura_referencia.md`
- `08_procedimiento_gestion_cambios.md`

No se indexan vacaciones, infraestructura, Terraform, actas ni otros documentos
ajenos al ámbito de DevAssist.

## Resultados

Ejecutar `python -m rag.busqueda` dentro de este proyecto para reproducir la
tabla medible con el modelo y el hardware disponibles. Las filas deben
registrarse aquí sin sustituir métricas reales por valores inventados.

| Configuración | Hit@1 | Hit@3 | MRR | Fallos | Latencia media |
|---|---:|---:|---:|---|---:|
| BM25 | 1.000 | 1.000 | 1.000 | — | 0.0008 s |
| Semántica por secciones | 1.000 | 1.000 | 1.000 | — | 0.1279 s |
| Híbrida RRF k=60 | 1.000 | 1.000 | 1.000 | — | 0.0630 s |
| Semántica 500 caracteres | 1.000 | 1.000 | 1.000 | — | 0.0260 s |
| Híbrida RRF k=10 + 500 caracteres | 1.000 | 1.000 | 1.000 | — | 0.0261 s |

La medición se hizo con las 13 preguntas relevantes del conjunto DevAssist y
el mismo corpus de cinco fuentes RAG. Las dos preguntas sin fuente no forman
parte del cálculo numérico. Todas las configuraciones resolvieron los 13 casos
dentro del top-1, por lo que no hay fallos que clasificar en vocabulario,
troceado o ambigüedad en esta muestra.

## Análisis y decisión

La tabla no debe darse por válida hasta medirla con el mismo conjunto, modelo
de embeddings y hardware para las cinco variantes. La decisión debe basarse en
Hit@1/Hit@3 y MRR, revisando cada fallo:

- vocabulario exacto frente a parafraseo;
- fragmento separado o contexto insuficiente;
- ambigüedad real de la pregunta;
- documento fuera del alcance de DevAssist.

La medición empírica no demuestra una degradación del troceado por secciones:
se mantiene el 1.000 en Hit@1, Hit@3 y MRR. Como no hay evidencia de que una
variante fija mejore la recuperación y el objetivo incluye citas trazables,
se conserva el troceado por secciones aprobado en el ADR-001.

Se selecciona **semántica persistente sobre fragmentos por secciones** como
configuración de implementación. La semántica base mantiene el comportamiento
ADR-001, recupera todos los casos en esta muestra y no añade la complejidad
operativa de mantener dos índices persistentes. Las variantes híbridas quedan
como mejora futura si aparecen fallos de códigos exactos.
