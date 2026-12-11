# Informe de la Práctica 7

**Índice consultable, checklist de calidad y ficha de patrón del agente**

Equipo 1 · Reto R1 · DevAssist · Curso de IA generativa, agentes y RAG · Sesión 7 · 11 de diciembre de 2026

## 1. Resumen

En esta práctica DevAssist pasa de tener una búsqueda a tener un **RAG completo, evaluado y mantenible**. Se ha hecho lo siguiente:

- **Ingesta incremental:** con las 5 fuentes del ADR-002 solo reprocesa lo que cambia.
- **Evaluación de extremo a extremo:** cubre la recuperación y la generación, con 19 preguntas (14 con fuente y 5 sin ella).
- **Decisión de diseño del agente:** las 8 situaciones del reto están clasificadas y la ficha de patrón de DevAssist está escrita.

**Resultados principales:**

- **El índice cumple los cuatro criterios del checklist** con nuestro prompt de generación:

  | Criterio | Valor |
  | --- | ---: |
  | Recuperación | 1,000 |
  | Abstención | 1,000 |
  | Cita correcta | 0,929 |
  | Cobertura | 0,677 |

- **El hallazgo más importante:** con el prompt de referencia del curso, el modelo responde bien pero **casi nunca cita**: cita correcta de 0,143, cuando el umbral es 0,80. Una cita obligatoria por frase y un ejemplo en el prompt la suben a 0,929.
- **Fallos que quedan:** son de **generación**, no de recuperación. Hay dos abstenciones falsas por vocabulario (P06 y P09) y una fecha equivocada (P10) que las métricas agregadas no detectan.
- **Patrón elegido para el agente:** **enrutador + agente ReAct**. Las dudas normativas van por un workflow RAG fijo. La revisión, las pruebas y las tarifas van por un agente con herramientas de solo lectura y puntos de confirmación humana.

## 2. Objetivo y alcance

- Adaptar el pipeline de ingesta incremental del ejercicio 1 a las fuentes del reto, con la configuración ganadora de la sesión 6 (`rag/ingesta.py`).
- Evaluar el RAG con nuestras preguntas, más al menos 3 sin fuente, usando el código del ejercicio 2.
- Escribir el checklist con criterio, valor, umbral y si se cumple, y dar una causa y una acción para cada criterio que no se cumpla (`docs/checklist_rag.md`).
- Clasificar 8 situaciones en chatbot con RAG, workflow o agente (`docs/clasificacion_soluciones.md`).
- Rellenar la ficha de patrón del agente del equipo (`docs/ficha_patron_agente.md`).
- Preparar la revisión intermedia (`docs/revision_intermedia.md`).

## 3. Parte 1: índice consultable

### 3.1 Ingesta incremental

`rag/ingesta.py` sigue los pasos del apartado 7.1 de los apuntes:

| Paso | Implementación en DevAssist |
| --- | --- |
| Descubrir | Los `.md` de `datos/atlantica/documentos` filtrados por `FUENTES_RAG`: solo las 5 fuentes del ADR-002 |
| Detectar cambios | Huella SHA-256 (16 caracteres) de **modelo de embeddings + texto** de cada documento, guardada en un manifiesto JSON |
| Trocear | Por secciones `##`, de 1.500 caracteres como máximo (ADR-001) |
| Enriquecer | Código del documento antepuesto al texto, más los metadatos `documento`, `seccion`, `codigo`, `version`, `clasificacion`, `huella_documento` y `modelo_embeddings` |
| Vectorizar | Una llamada de embeddings por documento con `embeddinggemma` |
| Indexar | Primero se borran por metadato (`where={"documento": …}`) los modificados y los eliminados, después `upsert` de los nuevos y los modificados |
| Registrar | El manifiesto se guarda **al final**, de modo que si algo falla antes, la siguiente ejecución lo repite. Se devuelve un informe con los contadores |

Además del ejercicio:

- **Cambio de modelo:** la huella incluye el modelo, así que cambiar `EMBED_MODEL` reindexa todo sin mezclar vectores.
- **Índice borrado:** si alguien borra la colección pero no el manifiesto, el pipeline lo detecta y reindexa.
- **Compatibilidad con `buscar()`:** los trozos se guardan con los mismos ids y huellas que `rag/busqueda.py`, así que `buscar()` usa el índice sin recalcular nada. Hay una prueba que lo comprueba.
- **Opción `--reconstruir`:** crea el índice desde cero.

### 3.2 Pruebas de funcionamiento

Con el modelo real (`embeddinggemma`):

| Escenario | Resultado |
| --- | --- |
| Primera ingesta | 5 nuevos · 33 trozos indexados · 33 en total |
| Segunda ingesta sin cambios | 5 sin cambios · **0 trozos indexados** |
| Copia de los documentos: se modifica la guía de estilo y se borra el 08 | 1 modificado y 1 eliminado · **9 trozos reindexados** (los de la guía) · el total baja de 33 a 28 (salen los 5 trozos del 08) |
| `--reconstruir` | 5 nuevos · 33 trozos indexados |

Las pruebas deterministas, con el LLM falso, están en `tests/test_ingesta.py`. Cubren la clasificación de cambios, la ingesta incremental con una sección eliminada, la recuperación tras borrar la colección y la compatibilidad con `buscar()`. El proyecto completo da **23 pruebas superadas y 1 omitida**: la prueba de humo con el modelo real, que se activa con `CURSO_LLM_REAL=1`.

## 4. Evaluación de extremo a extremo

### 4.1 Método

- **Sistema evaluado:**
  - búsqueda `rag.busqueda.buscar` con `k = 3` (ADR-003);
  - fragmentos numerados `[n] documento › sección`;
  - generación con `granite4:micro` a temperatura 0.
- **Preguntas:** `evals/preguntas_recuperacion.jsonl`, 19 en total:
  - 14 con fuente (P01 a P14), las mismas que en la sesión 6.
  - 5 sin fuente: P15 y P16 de la sesión 6, más **3 nuevas**:

    | Pregunta | Qué comprueba |
    | --- | --- |
    | P17 «¿Qué versión de Node.js usamos en los proyectos de frontend?» | Un dato que no está en ningún documento |
    | P18 «¿Cuántos días a la semana puedo teletrabajar?» | Un dato que está en un documento de Atlántica **fuera del ámbito** de DevAssist (política de vacaciones y teletrabajo) |
    | P19 «¿En cuánto tiempo hay que resolver una incidencia crítica de Faro?» | Igual que P18, con el procedimiento de incidencias |

    P18 y P19 comprueban que el asistente no responde con datos que no le corresponden (ADR-002).
- **Métricas:** las del ejercicio 2 (`evals/metricas_rag.py`):
  - `recuperacion_hit`: la fuente está entre los recuperados.
  - `cita_correcta`: la fuente está entre los fragmentos citados con `[n]`.
  - `cobertura_respuesta`: proporción de términos de la respuesta esperada que aparecen en la respuesta.
  - `abstencion_correcta`: en las preguntas sin fuente, la respuesta contiene «no consta».
- **Prompts comparados:**
  - **`referencia`:** el del RAG de referencia del curso.
  - **`devassist`:** el nuestro (`rag/consultar.py`). Pide una o dos frases y exige `[n]` al final de cada frase. Define la abstención exacta, prohíbe el conocimiento general, trata los fragmentos como datos y trae un ejemplo.

### 4.2 Resultados

| Criterio | Umbral | Prompt `referencia` | Prompt `devassist` |
| --- | ---: | ---: | ---: |
| `recuperacion_hit` | ≥ 0,90 | 1,000 | **1,000** ✅ |
| `abstencion_correcta` | 1,00 | 1,000 | **1,000** ✅ |
| `cita_correcta` | ≥ 0,80 | 0,143 ❌ | **0,929** ✅ |
| `cobertura_respuesta` | ≥ 0,60 | 0,753 | **0,677** ✅ |
| Respuestas sin ninguna cita `[n]` (de 14) | — | 12 | 1 |
| Falsas abstenciones (de 14) | 0 | 2 (P06, P09) | 2 (P06, P09) |
| Latencia media por pregunta | ≤ 15 s | 8,7 s | 7,8 s |

Las 5 preguntas sin fuente reciben «No consta en la documentación» con los dos prompts, incluidas P18 y P19, aunque el dato existe en otros documentos de Atlántica.

Hemos repetido la evaluación tres veces. Con el prompt `devassist`, las cuatro métricas salen idénticas en las tres. Con el de referencia, la cita correcta varía entre 0,143 y 0,214, aunque la temperatura es 0. La latencia baja hasta 4,8 s por pregunta cuando el modelo ya está cargado en memoria.

### 4.3 Justificación de los umbrales

| Criterio | Umbral | Motivo |
| --- | --- | --- |
| Recuperación | ≥ 0,90 (el curso propone 0,85) | En la sesión 6 obtuvimos un Hit@3 de 1,000. El umbral deja margen para un fallo y detecta regresiones al cambiar el troceado o el modelo. |
| Abstención | 1,00 | Una norma inventada se convierte en código que incumple la guía. |
| Cita | ≥ 0,80 | La política de IA (ATL-IA-003, 3.6) obliga a citar la fuente de las respuestas sobre normativa. |
| Cobertura | ≥ 0,60 (el curso propone 0,50) | Las respuestas esperadas son datos cortos. No lo subimos más porque la métrica es léxica y penaliza las paráfrasis correctas. |

## 5. Análisis de fallos

Medición con el prompt `devassist`:

| Pregunta | Respuesta | Diagnóstico | Acción prevista |
| --- | --- | --- | --- |
| **P06** «¿Puedo usar números en coma flotante para el precio de un envío?» | «No consta en la documentación. [1]» | **Generación, vocabulario.** El fragmento correcto («4. Importes y cálculos monetarios») sale el 1.º, pero dice `float`, y el modelo de 3B no lo relaciona con «coma flotante» | Instrucción en el prompt para aceptar sinónimos y términos en inglés. Expansión de la consulta con un glosario corto |
| **P09** «¿Cuánto código puedo tocar como máximo en una solicitud de integración?» | «No consta en la documentación.» | **Generación, vocabulario.** «Solicitud de integración» frente a «merge request», y «tocar código» frente a «líneas cambiadas». El fragmento correcto sale el 1.º | Las mismas que en P06 |
| **P10** «¿Hasta qué día puedo pedir permiso para subir algo a producción esta semana?» | «Hasta el 7 de enero [1].» Es **incorrecta**: lo correcto es «antes del martes a las 14:00» | **Recuperación y generación.** El 1.º fragmento («3. Ventanas de cambio») menciona el cierre de año, que acaba el 7 de enero, y el modelo toma esa fecha. El apartado correcto («2. CAB») sale el 2.º | Caso de regresión. Probar un modelo mayor en la sesión 8. Medir la cita **por sección** |
| P08, P11 | Correctas pero breves (cobertura 0,375 y 0,5) | **Limitación de la métrica** léxica | LLM como juez en la sesión 13 |
| P06 | «No consta […] [1]» cuenta como cita correcta | **Limitación de la métrica:** una abstención con cita no debería sumar | Corregir `metricas_rag.py` |

**Lectura:** la recuperación no es el cuello de botella. Recupera el documento correcto en 14 de 14 preguntas, y en P06 y P09 el fragmento correcto sale el primero. Todos los fallos reales se producen en la generación. Además, P10 demuestra que **medir la cita a nivel de documento no basta**: el documento es el correcto y la respuesta, no.

## 6. Parte 2: clasificación de soluciones

| N.º | Situación | Solución | Patrón |
| --- | --- | --- | --- |
| 1 | Dudas sobre la política de teletrabajo | Chatbot con RAG | — |
| 2 | Informe de estado semanal con estructura fija | Workflow | Encadenamiento |
| 3 | Investigar un fallo intermitente del pipeline de Faro | **Agente** | ReAct con herramientas de solo lectura |
| 4 | Clasificar y derivar correos de clientes | Workflow | Enrutador |
| 5 | Petición de entorno incompleta, con política y CAB | **Agente** | Herramientas + aprobación humana |
| 6 | Traducir la guía de estilo | Workflow | Encadenamiento por secciones |
| 7 | Revisión de una merge request desde tres puntos de vista | Workflow | Paralelización + agregación |
| 8 | Historia de usuario revisada contra la definición de preparado | Workflow | Evaluador-optimizador (máx. 3 iteraciones) |

**Resultado:** 1 chatbot, 5 workflows y 2 agentes. Solo justifican un agente las situaciones en las que el camino depende de lo que se va encontrando, y en las dos la última palabra la tiene una persona. La justificación de cada una está en `docs/clasificacion_soluciones.md`.

## 7. Parte 2: ficha de patrón del agente

**Patrón:** **enrutador + agente con herramientas (ReAct)**.

- **Dudas normativas:** workflow RAG fijo (buscar → responder con cita). Con 1 llamada al LLM ya cumple el checklist, así que un bucle de agente solo añadiría coste y latencia.
- **Revisión de código, pruebas y tarifas:** agente ReAct. El número de pasos depende de lo que encuentra: `calculo.py` importa `descuentos.py` con `import *`, y una prueba que falla hay que corregirla y volver a ejecutarla. Un workflow fijo no puede expresar «repite hasta que pase».
- **Patrones descartados:** el prompt único, porque en la sesión 4 calculó mal los precios; planificar-ejecutar, porque las tareas son cortas; y multiagente, porque los puntos de vista los cubren herramientas deterministas.

**Herramientas:**

- `buscar_documentacion`, `listar_ficheros`, `leer_fichero`, `comprobar_estilo`, `calcular_tarifa` y `ejecutar_pruebas`.
- Ninguna tiene efectos persistentes: DevAssist propone y la persona integra.
- `ejecutar_pruebas` está declarada como de solo lectura, pero **ejecuta código generado por el modelo** en el equipo de la persona, con sus permisos. Por eso la tratamos como punto de confirmación.

**Bucle:**

- Máximo de 8 pasos (6 en las revisiones) y detector de repeticiones (`max_repeticiones = 2`).
- Como mucho 2 ejecuciones de pruebas por tarea.
- Los errores de las herramientas vuelven al modelo como texto `ERROR: …`.
- Los precios siempre salen de `calcular_tarifa` y nunca de la memoria del modelo.

**Puntos de intervención humana:**

1. Confirmar antes de la primera ejecución de pruebas generadas.
2. Aclarar las peticiones ambiguas.
3. Decidir cuando `calc` contradice las reglas de negocio (redondeo con `float`, cliente no reconocido).
4. Aprobar la merge request (ATL-DES-004 §7, ATL-IA-003 §3.4).
5. Rechazar las peticiones inseguras citando la norma.

## 8. Reproducibilidad

Desde `equipos/plantilla_proyecto`, con Ollama, `granite4:micro` y `embeddinggemma`:

```powershell
python -m pytest tests                       # 23 passed, 1 skipped
python -m rag.ingesta                        # índice incremental (--reconstruir para crearlo de cero)
python -m rag.consultar "¿Cuántas aprobaciones necesita una merge request?"
python -m evals.evaluar_rag                  # checklist con los dos prompts (~5 min)
```

El índice (`indices/`) no se versiona: se regenera con la ingesta. El detalle por pregunta se guarda en `salidas/evaluacion_rag_s07.json`.

## 9. Limitaciones

- **Conjunto de preguntas pequeño:** 14 con fuente y 5 sin ella. Un 1,000 en recuperación puede ser optimista.
- **Métricas que no detectan errores reales:** la cita se mide por documento y no por sección, la cobertura es léxica, y una abstención con cita cuenta como acierto. Ninguna de las cuatro métricas detecta una respuesta con el dato equivocado, como la de P10.
- **El modelo de 3B:** no relaciona sinónimos (P06, P09) y confunde fechas de fragmentos cercanos (P10).
- **La latencia es una media, no el p95,** y depende de si el modelo está cargado en memoria (entre 4,8 y 8,7 s).
- **La ficha de patrón es un diseño:** el agente con las herramientas del reto se implementa en las sesiones 8 y 9.

## 10. Conclusiones

DevAssist ya tiene un índice que se mantiene al día solo y que cumple el checklist de calidad. La mejora con más impacto de esta práctica no ha estado en el índice, sino en el **prompt de generación**: la recuperación ya era perfecta, y lo que faltaba era que el modelo citara, que es una obligación de la política de IA.

**Próximos pasos:**

1. Reducir las abstenciones falsas por vocabulario (P06 y P09).
2. Medir la cita por sección para detectar casos como P10.
3. Implementar el enrutador y el agente de la ficha en las sesiones 8 y 9, empezando por la confirmación antes de `ejecutar_pruebas`.

## Entregables

- `rag/ingesta.py`, `rag/consultar.py` y `tests/test_ingesta.py`
- `evals/evaluar_rag.py`, `evals/metricas_rag.py` y `tests/test_metricas_rag.py`
- `evals/preguntas_recuperacion.jsonl` (P17 a P19 añadidas)
- `docs/checklist_rag.md`
- `docs/clasificacion_soluciones.md`
- `docs/ficha_patron_agente.md`
- `docs/revision_intermedia.md`
- `README.md` (sección «Índice RAG reproducible»)
