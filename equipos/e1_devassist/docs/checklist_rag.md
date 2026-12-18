# Checklist de calidad del RAG · DevAssist

> Sesión 7 · Equipo 1 · Reto R1 · DevAssist

## Qué se evalúa

- **Sistema:** el RAG de las preguntas normativas de DevAssist.
  - **Índice:** `rag/ingesta.py` (ingesta incremental de las 5 fuentes del ADR-002, troceado por secciones con el código del documento antepuesto, `embeddinggemma`, Chroma persistente, 33 trozos).
  - **Búsqueda:** `rag/busqueda.py`, la configuración ganadora de la sesión 6, con `k = 3` (ADR-003).
  - **Generación:** `granite4:micro` a temperatura 0.
- **Preguntas:** `evals/preguntas_recuperacion.jsonl`, 19 en total:
  - 14 con fuente.
  - 5 sin fuente. A las 2 de la sesión 6 (P15 y P16) se añaden 3 nuevas:
    - **P17** (Node.js): no está en ningún documento.
    - **P18** (teletrabajo) y **P19** (plazo de una incidencia crítica): están en documentos de Atlántica **fuera del ámbito** de DevAssist. Comprueban que el asistente no responde con datos que no le corresponden (ADR-002).
- **Métricas:** las del ejercicio 2 de la sesión 7 (`evals/metricas_rag.py`).
- **Prompts comparados:**
  - **`referencia`:** el prompt del RAG de referencia del curso, como línea base.
  - **`devassist`:** nuestro prompt. Exige una cita `[n]` al final de cada frase, pide una o dos frases, define la abstención exacta y trae un ejemplo.
- **Reproducir:**
  ```bash
  python -m rag.ingesta
  python -m evals.evaluar_rag
  ```
  El detalle por pregunta se guarda en `salidas/evaluacion_rag_s07.json`.
- **Fecha de la medición:** 11/12/2026. Hicimos dos ejecuciones. El prompt `devassist` dio exactamente las mismas métricas en las dos. El de referencia varió algo en las citas (0,214 y 0,143), aunque la temperatura es 0. La tabla recoge la segunda ejecución, que es la que está guardada en el JSON.

## Checklist

Medición con el prompt **`devassist`**, que es el que adoptamos:

| Criterio | Valor | Umbral | ¿Cumple? |
| --- | ---: | ---: | --- |
| La fuente correcta está entre los 3 recuperados (`recuperacion_hit`) | 1,000 (14/14) | ≥ 0,90 | Sí |
| Se abstiene en las preguntas sin fuente (`abstencion_correcta`) | 1,000 (5/5) | 1,00 | Sí |
| Cita la fuente correcta con `[n]` (`cita_correcta`) | 0,929 (13/14) | ≥ 0,80 | Sí |
| Cubre los términos clave de la respuesta esperada (`cobertura_respuesta`) | 0,677 | ≥ 0,60 | Sí |
| *Complementario:* no se abstiene cuando sí hay fuente (falsas abstenciones) | 2/14 (P06, P09) | 0 | **No** |
| *Complementario:* respuestas con un dato equivocado | 1/14 (P10) | 0 | **No** |
| *Informativo:* latencia media por pregunta (búsqueda y generación) | 7,8 s | ≤ 15 s | Sí |

Comparación con la línea base (mismo índice y mismas preguntas):

| Criterio | Prompt `referencia` | Prompt `devassist` |
| --- | ---: | ---: |
| `recuperacion_hit` | 1,000 | 1,000 |
| `abstencion_correcta` | 1,000 | 1,000 |
| `cita_correcta` | **0,143** (no cumple) | **0,929** |
| `cobertura_respuesta` | 0,753 | 0,677 |
| Falsas abstenciones | 2/14 (P06, P09) | 2/14 (P06, P09) |
| Latencia media | 8,7 s | 7,8 s |

Con el prompt de referencia, el modelo responde bien pero **no cita**: 12 de 14 respuestas no llevan `[n]`. Esto incumple la política de IA (ATL-IA-003, apartado 3.6: «las respuestas de IA sobre normativa […] deben citar la fuente documental»). El prompt `devassist` lo corrige. A cambio, la cobertura baja 0,08, porque las respuestas son más cortas («En el gestor de secretos corporativo [1]»), aunque correctas.

## Justificación de los umbrales

| Criterio | Umbral | Por qué |
| --- | --- | --- |
| Recuperación | ≥ 0,90 (el curso propone 0,85) | En la sesión 6 la configuración ganadora dio Hit@3 = 1,000. Un 0,90 deja margen para un fallo cuando el conjunto crezca, pero detecta una regresión al cambiar de troceado o de modelo. |
| Abstención | 1,00 | Una norma inventada se convierte en código que incumple la guía. Ninguna pregunta sin fuente puede recibir una respuesta inventada. |
| Cita | ≥ 0,80 | Obligación de la política de IA (3.6). La persona desarrolladora tiene que poder abrir el apartado y comprobarlo. |
| Cobertura | ≥ 0,60 (el curso propone 0,50) | Las respuestas esperadas son datos cortos y concretos («100 caracteres», «FastAPI»). Como es una métrica léxica, penaliza las paráfrasis correctas, así que no la subimos más. |
| Falsas abstenciones y datos equivocados | 0 | No las mide el código del ejercicio 2. Las añadimos al revisar el detalle, porque las métricas agregadas no las detectan (ver P10). |
| Latencia | ≤ 15 s | Es una consulta interactiva en un portátil, con el modelo local. Es la media, no el p95: con 19 preguntas el p95 no es fiable. |

## Criterios que no se cumplen: causa y acción prevista

| Pregunta | Qué pasa | Causa | Acción prevista | Responsable |
| --- | --- | --- | --- | --- |
| **P06** «¿Puedo usar números en coma flotante para el precio de un envío?» | Responde «No consta en la documentación. [1]». El fragmento correcto («4. Importes y cálculos monetarios») sale **el 1.º** | **Generación, vocabulario.** El fragmento dice `float` y `decimal.Decimal`. El modelo de 3B no relaciona «coma flotante» con `float` | Añadir al prompt: «si el fragmento trata el tema con otras palabras o en inglés, responde con él». Probar una expansión de la consulta con un glosario corto (coma flotante → `float`, solicitud de integración → merge request) | Ingeniería de IA |
| **P09** «¿Cuánto código puedo tocar como máximo en una solicitud de integración?» | Responde «No consta». El fragmento correcto («7. Control de versiones») sale **el 1.º** | **Generación, vocabulario.** «Solicitud de integración» frente a «merge request», y «tocar código» frente a «líneas cambiadas» | Las mismas que en P06 | Ingeniería de IA |
| **P10** «¿Hasta qué día puedo pedir permiso para subir algo a producción esta semana?» | Responde «Hasta el 7 de enero [1]». **Es un error:** lo correcto es «antes del martes a las 14:00» | **Recuperación y generación.** El 1.º fragmento («3. Ventanas de cambio») habla del cierre de año, que acaba el 7 de enero, y el modelo toma esa fecha. El apartado con la respuesta («2. CAB») sale el 2.º. La métrica `cita_correcta` lo da por bueno, porque el documento es el correcto | Añadir P10 como caso de regresión con comprobación del dato. En la sesión 8, probar un modelo mayor del servidor para preguntas de plazos. Medir la cita a nivel de **sección**, no solo de documento | Producto y calidad · Ingeniería de conocimiento |
| P08, P11 (cobertura 0,375 y 0,5) | Respuestas correctas pero cortas | **Limitación de la métrica**, no del sistema: cuenta palabras de la respuesta esperada | No cambiamos el sistema. En la sesión 13 añadiremos LLM como juez (*answer correctness*) | Producto y calidad |
| P06 con «No consta […] [1]» | Cuenta como cita correcta | **Limitación de la métrica:** una abstención con cita no debería sumar | Corregir en `evals/metricas_rag.py`: la cita solo cuenta si la respuesta no es una abstención | Producto y calidad |

## Conclusión

El índice cumple el checklist con el prompt `devassist`. La recuperación es perfecta y no es el cuello de botella. Los tres fallos que quedan están en la **generación** del modelo pequeño:

- dos abstenciones falsas por vocabulario (P06 y P09);
- una fecha equivocada (P10).

Adoptamos el prompt `devassist` para las preguntas normativas del agente (ver `docs/ficha_patron_agente.md`) y dejamos P06, P09 y P10 como casos de regresión.
