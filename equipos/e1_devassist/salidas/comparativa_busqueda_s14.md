Modelo de embeddings: embeddinggemma · 14 preguntas con fuente · 33 trozos por secciones · 30 trozos de 500 caracteres

| Configuración | Hit@1 | Hit@3 | MRR@3 | Fallos (pN = posición del documento correcto) | Latencia media |
|---|---:|---:|---:|---|---:|
| BM25 (secciones) | 0.714 | 0.786 | 0.750 | P07, P08, P09, P14 (p2) | 0.1 ms |
| Semántica `embeddinggemma` (secciones) | 1.000 | 1.000 | 1.000 | — | 16.5 ms |
| Híbrida RRF k=60 (secciones) | 0.786 | 0.857 | 0.810 | P07, P08 (p3), P09 | 17.3 ms |
| Semántica con trozos fijos de 500 caracteres | 1.000 | 1.000 | 1.000 | — | 16.9 ms |
| Variante: híbrida RRF k=10 (secciones) | 0.786 | 0.857 | 0.810 | P07, P08 (p3), P09 | 17.3 ms |
| Control: semántica por secciones sin código en el texto | 0.929 | 1.000 | 0.952 | P14 (p3) | 17.2 ms |

| Configuración | Pregunta | Tipo | Posición | Top-3 recuperado |
|---|---|---|---|---|
| BM25 (secciones) | P07 | parafraseada | >3 | 04_guia_estilo_python.md › Introducción · 02_politica_seguridad_informacion.md › 1. Objeto · 02_politica_seguridad_informacion.md › 2. Clasificación de la información |
| BM25 (secciones) | P08 | parafraseada | >3 | 05_arquitectura_referencia.md › 3. Estructura de un servicio · 05_arquitectura_referencia.md › 1. Principios · 04_guia_estilo_python.md › 5. Errores y registro |
| BM25 (secciones) | P09 | parafraseada | >3 | 08_procedimiento_gestion_cambios.md › 5. Cambios realizados con ayuda de IA · 08_procedimiento_gestion_cambios.md › 2. Comité de Cambios (CAB) · 08_procedimiento_gestion_cambios.md › 4. Cambios de emergencia |
| BM25 (secciones) | P14 | codigo_sigla | 2 | 02_politica_seguridad_informacion.md › 2. Clasificación de la información · 05_arquitectura_referencia.md › 3. Estructura de un servicio · 05_arquitectura_referencia.md › 5. Registros de decisión de arquitectura (ADR) |
| Híbrida RRF k=60 (secciones) | P07 | parafraseada | >3 | 04_guia_estilo_python.md › Introducción · 02_politica_seguridad_informacion.md › 5. Secretos · 02_politica_seguridad_informacion.md › 2. Clasificación de la información |
| Híbrida RRF k=60 (secciones) | P08 | parafraseada | 3 | 05_arquitectura_referencia.md › 3. Estructura de un servicio · 05_arquitectura_referencia.md › 4. Componentes de IA generativa · 02_politica_seguridad_informacion.md › 7. Proveedores |
| Híbrida RRF k=60 (secciones) | P09 | parafraseada | >3 | 08_procedimiento_gestion_cambios.md › 5. Cambios realizados con ayuda de IA · 02_politica_seguridad_informacion.md › 6. Incidentes de seguridad · 08_procedimiento_gestion_cambios.md › 2. Comité de Cambios (CAB) |
| Variante: híbrida RRF k=10 (secciones) | P07 | parafraseada | >3 | 04_guia_estilo_python.md › Introducción · 02_politica_seguridad_informacion.md › 5. Secretos · 02_politica_seguridad_informacion.md › 2. Clasificación de la información |
| Variante: híbrida RRF k=10 (secciones) | P08 | parafraseada | 3 | 05_arquitectura_referencia.md › 3. Estructura de un servicio · 05_arquitectura_referencia.md › 4. Componentes de IA generativa · 02_politica_seguridad_informacion.md › 7. Proveedores |
| Variante: híbrida RRF k=10 (secciones) | P09 | parafraseada | >3 | 08_procedimiento_gestion_cambios.md › 5. Cambios realizados con ayuda de IA · 02_politica_seguridad_informacion.md › 6. Incidentes de seguridad · 08_procedimiento_gestion_cambios.md › 2. Comité de Cambios (CAB) |
| Control: semántica por secciones sin código en el texto | P14 | codigo_sigla | 3 | 03_politica_uso_ia.md › 1. Objeto y alcance · 03_politica_uso_ia.md › 6. Contacto · 05_arquitectura_referencia.md › 5. Registros de decisión de arquitectura (ADR) |

Similitud top-1 de las preguntas con fuente (semántica): mín. 0.407, media 0.496
Similitud top-1 de las preguntas sin fuente: P15: 0.445 (03_politica_uso_ia.md › 5. Formación); P16: 0.490 (03_politica_uso_ia.md › 5. Formación); P17: 0.313 (05_arquitectura_referencia.md › 2. Pila tecnológica estándar); P18: 0.290 (08_procedimiento_gestion_cambios.md › 3. Ventanas de cambio); P19: 0.408 (02_politica_seguridad_informacion.md › 6. Incidentes de seguridad)
