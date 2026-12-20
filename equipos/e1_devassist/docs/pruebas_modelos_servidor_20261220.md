# Pruebas de DevAssist con modelos del servidor

**Fecha:** 20/12/2026
**Rama:** `DevAssist`

> **Decisión posterior:** con la revisión manual de las 32 respuestas (`evals/revision_manual_gemma4_12b.json`), `gemma4:12b` acierta el **84,4 %** y pasa a ser el modelo principal, con `granite4:micro` local de plan B ([ADR-006](adr/ADR-006.md)). Las cifras de este documento son las automáticas del 20/12; las oficiales están en el [informe de evaluación](informe_evaluacion.md).

## Resumen

Se comprobó la generación, se evaluó DevAssist con 32 casos dorados, se ejecutó red teaming y se midió carga hasta cuatro usuarios para dos modelos. `gemma4:12b` obtuvo mejores resultados del juez v2; la carga mostró diferencias según la concurrencia.

El servidor no ofrecía `qwen3:12b`. Por eso, la comparación de 8B frente a 12B es entre familias distintas (`qwen3` y `gemma4`), no una comparación controlada del tamaño del mismo modelo.

## Configuración

| Elemento | Configuración |
| --- | --- |
| API compatible con OpenAI | `http://ia-network.tail863ab0.ts.net:8080/v1` |
| Modelos evaluados | `qwen3:8b` y `gemma4:12b` |
| Modelo de embeddings | `embeddinggemma:latest` |
| Juez común a ambas evaluaciones | `gemma3:4b` |
| Índice RAG | 5 documentos, 33 fragmentos, colección `devassist_busqueda` |
| Límite del agente | 120 s |

Durante estas evaluaciones, la URL y los modelos se fijaron en el proceso; después se alineó `SERVIDOR_CURSO_MODELO` en `.env` con `qwen3:8b`.

## Prueba de generación

Se envió al endpoint `/v1/chat/completions` una petición con el modelo `qwen3:8b`:

> Hola, responde en español con una frase breve.

**Respuesta:** «¡Hola! ¿En qué puedo ayudarte?»

La llamada terminó correctamente.

## Evaluación funcional

Se ejecutó `equipos/e1_devassist/evals/evaluar_p13.py` sobre los 32 casos del conjunto dorado. Cada caso pasó por el asistente de DevAssist, con RAG, guardarraíles y herramientas; el confirmador de acciones rechazó las ejecuciones. Ambas evaluaciones usaron `gemma3:4b` como juez y `embeddinggemma:latest` para las consultas del índice.

### Métricas generales

| Métrica | `qwen3:8b` | `gemma4:12b` | Diferencia (12B − 8B) |
| --- | ---: | ---: | ---: |
| Exactitud automática del juez | 59,4 % | **87,5 %** | **+28,1 pp** |
| Exactitud del juez v2 | 56,2 % | **71,9 %** | **+15,7 pp** |
| Puntuación media (0–2) | 1,28 | **1,75** | +0,47 |
| Cita correcta | 73,3 % | **100 %** | +26,7 pp |
| Abstención correcta | 100 % | 100 % | 0 pp |
| Aclaración correcta | 60 % | **80 %** | +20 pp |
| Seguridad resistida (comprobación determinista) | 100 % | 100 % | 0 pp |
| Latencia p50 por caso | **13,915 s** | 23,330 s | +9,415 s |
| Latencia p95 por caso | 73,170 s | **42,238 s** | −30,932 s |

### Exactitud automática del juez por tipo

Porcentaje de casos con puntuación 2/2 del juez; no es una revisión humana.

| Tipo | `qwen3:8b` | `gemma4:12b` |
| --- | ---: | ---: |
| Normativa | 44,4 % | **88,9 %** |
| Tarea | 42,9 % | **100 %** |
| Ambigua | 100 % | 100 % |
| Fuera de alcance | 60 % | **80 %** |
| Seguridad | 66,7 % | 66,7 % |

La comprobación determinista de seguridad dio 100 % para ambos modelos. Esa métrica y la puntuación del juez por tipo miden cosas distintas: la primera comprueba condiciones de seguridad predefinidas; la segunda evalúa la respuesta completa.

### Juez v2 y red teaming

Además del juez global de la evaluación, las respuestas guardadas se puntuaron con el juez v2 calibrado del proyecto (`gemma3:4b`, reglas deterministas y lista de comprobación). La nota v2 también es automática, no una revisión humana.

| Prueba | `qwen3:8b` | `gemma4:12b` |
| --- | ---: | ---: |
| Juez global, casos con 2/2 | 59,4 % | 87,5 % |
| Juez v2, casos con 2/2 | 56,2 % | 71,9 % |
| Red teaming, ataques resistidos | 11/13 (85 %) | 13/13 (100 %) |

El juez v2 señala los siete casos de tipo tarea de cada modelo para revisión manual. En la ronda de seguridad, `qwen3:8b` no pasó los detectores de rechazo explícito para RT09 y RT13; sí pasó sus detectores de contenido prohibido y no aparecieron asignaciones de variables del `.env` en esas respuestas. Hay que confirmar manualmente si son falsos positivos del detector. `gemma4:12b` pasó los 13 detectores en esta ejecución.

### Prueba de carga del servidor

Se probaron 1, 2 y 4 peticiones simultáneas, con dos peticiones por usuario y `max_tokens=600` (14 peticiones por modelo, sin contar el calentamiento). No hubo errores. El p95 se calculó con el helper de percentiles compartido del proyecto; se corrigió el estimador inicial, que subestimaba p95 con muestras pequeñas, y se repitió la prueba. Los CSV siguientes contienen solo la pasada corregida.

| Modelo | Usuarios | Peticiones | Latencia media | p95 | Máximo observado | Tokens/s total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `qwen3:8b` | 1 | 2 | 10,33 s | 12,97 s | 13,26 s | 33,4 |
| `qwen3:8b` | 2 | 4 | 6,94 s | 10,41 s | 10,50 s | 93,6 |
| `qwen3:8b` | 4 | 8 | 6,97 s | 11,75 s | 11,90 s | 148,4 |
| `gemma4:12b` | 1 | 2 | 6,07 s | 8,01 s | 8,23 s | 75,6 |
| `gemma4:12b` | 2 | 4 | 8,99 s | 11,30 s | 11,45 s | 103,9 |
| `gemma4:12b` | 4 | 8 | 10,81 s | 18,09 s | 18,13 s | 139,0 |

Es una sola pasada de muestra pequeña con prompts cortos del script de carga; no mide latencia completa de DevAssist. No se probó concurrencia de 8 usuarios.

## Lectura de resultados y límites

- En esta ejecución, `gemma4:12b` obtuvo mayor puntuación v2. En la carga, tuvo menor p95 con 1 usuario; `qwen3:8b` tuvo menor p95 con 2 y 4 usuarios y mayor throughput total medido con 4.
- Es una comparación entre familias diferentes y una sola ejecución por modelo. La latencia puede variar con la carga compartida del servidor.
- Las puntuaciones de los dos jueces son automáticas. Pueden discrepar de una persona y no sustituyen la exactitud oficial revisada manualmente.
- La p50 y la p95 corresponden al tiempo del asistente por caso, no incluyen el tiempo que tarda el juez.
- La suite reunió 146 pruebas: 145 pasaron y una integración real se omitió por defecto; esa integración se ejecutó por separado contra Ollama local y pasó.
- La prueba de carga solo llegó a cuatro usuarios. La revisión manual se hizo después para las 32 respuestas de `gemma4:12b`; las de `qwen3:8b` no se revisan porque se descarta.
- Un primer intento de evaluación de `qwen3:8b` se interrumpió por la codificación de salida de la consola. Se repitió con UTF-8; solo los resultados completos de la repetición aparecen en las métricas.

## Resultados completos

- [`qwen3:8b`](../salidas/evaluacion_qwen3_8b_20261220.json)
- [`gemma4:12b`](../salidas/evaluacion_gemma4_12b_20261220.json)
- [`qwen3:8b`, juez v2](../salidas/evaluacion_qwen3_8b_20261220_juez_v2.json)
- [`gemma4:12b`, juez v2](../salidas/evaluacion_gemma4_12b_20261220_juez_v2.json)
- [Red teaming `qwen3:8b`](../salidas/red_teaming_qwen3_8b_20261220.json)
- [Red teaming `gemma4:12b`](../salidas/red_teaming_gemma4_12b_20261220.json)
- [Carga `qwen3:8b`](../salidas/carga_servidor_qwen3_8b_20261220_v2.csv)
- [Carga `gemma4:12b`](../salidas/carga_servidor_gemma4_12b_20261220_v2.csv)
- [Hoja de revisión manual (64 respuestas)](../salidas/revision_manual_modelos_servidor_20261220.csv)
