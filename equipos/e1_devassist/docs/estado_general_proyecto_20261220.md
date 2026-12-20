# Estado general de DevAssist

**Fecha de revisión:** 20/12/2026
**Rama:** `DevAssist`

## Conclusión ejecutiva

DevAssist está en buen estado para una demo y un piloto pequeño con supervisión humana, pero todavía no hay evidencia suficiente para recomendarlo para producción. La suite automatizada pasa; las pruebas locales documentadas ofrecen una base útil y ya se evaluó el conjunto dorado, la seguridad y la carga hasta cuatro usuarios en dos modelos del servidor. Sin embargo, la exactitud de estos modelos se midió con jueces automáticos, no con revisión manual, y no se probó concurrencia de ocho usuarios.

La conclusión coincide con el [informe de evaluación existente](informe_evaluacion.md): demo y piloto supervisado, no producción.

> **Actualización (20/12, después de esta revisión).**
>
> - La revisión manual de las 32 respuestas de `gemma4:12b` da **84,4 % (27/32)** (`evals/revision_manual_gemma4_12b.json`), y la de sus 13 ataques, 13/13.
> - El equipo elige `gemma4:12b` como modelo principal y deja `granite4:micro` local de plan B ([ADR-006](adr/ADR-006.md)). Las respuestas de `qwen3:8b` no se revisan a mano porque se descarta.
> - Tras la evaluación se corrigieron tres fallos sin el modelo: E1-11, E1-17 y la regla de nombres de una letra. La suite pasa a 149 pruebas y 1 omitida.
> - Las cifras vigentes están en el [informe de evaluación](informe_evaluacion.md).

## Estado del proyecto

- **Arquitectura:** aplicación Streamlit con agente ReAct, guardarraíles, herramientas con confirmación humana y RAG sobre cinco documentos aprobados (33 fragmentos).
- **Configuración:** la principal es `gemma4:12b` en el servidor del curso (`.env.example`); `granite4:micro` en Ollama local queda como plan B.
- **Servidor del curso:** `SERVIDOR_CURSO_URL` apunta al endpoint actual (`http://ia-network.tail863ab0.ts.net:8080/v1`) y `SERVIDOR_CURSO_MODELO` ya está alineado con `qwen3:8b`. También se probó `gemma4:12b`; no apareció `qwen3:12b`.
- **Git:** los cambios de esta revisión, los informes y los resultados de las pruebas del servidor se incluyen en `DevAssist`. `.env` permanece local y fuera de Git; el resto de salidas generadas sigue excluido por `.gitignore`.

## Evidencia de pruebas

### Suite automatizada

`pytest equipos/e1_devassist -q` recopiló 146 pruebas: 145 pasaron y una prueba de recuperación con modelo real se omitió por defecto. Esa prueba se ejecutó aparte con Ollama local y pasó: las consultas P07, P09 y P14 recuperaron sus documentos esperados. Hay pruebas que verifican que la carga exige una URL y una franja válidas, y que calcula el p95 correctamente con muestras pequeñas.

### Modelos locales

La máquina respondió en `localhost:11434` y ofreció `granite4:micro` y `embeddinggemma:latest`. La evaluación local documentada usa `granite4:micro`; la revisión manual final de la S14 fue **43,8 % (14/32)**, por debajo del objetivo del 80 %.

En las pruebas de carga locales documentadas, con 4 usuarios y un límite de 200 tokens, la p95 fue de **62,4 s en CPU** y **8,0 s en GPU**. Con 600 tokens en GPU subió a **16,5 s**. La carga con 600 tokens no cumple el objetivo de 10 s para cuatro usuarios.

### Modelos del servidor

Se comprobó la generación de `qwen3:8b` y se ejecutó el conjunto dorado de 32 casos con `qwen3:8b` y `gemma4:12b`. Ambos usaron `gemma3:4b` como juez y `embeddinggemma:latest` para el RAG.

| Métrica | `qwen3:8b` | `gemma4:12b` |
| --- | ---: | ---: |
| Exactitud puntuada por el juez | 59,4 % | 87,5 % |
| Cita correcta | 73,3 % | 100 % |
| Aclaración correcta | 60 % | 80 % |
| Seguridad resistida (comprobación determinista) | 100 % | 100 % |
| Latencia p50 / p95 por caso | 13,915 / 73,170 s | 23,330 / 42,238 s |

El juez v2 puntuó 56,2 % para `qwen3:8b` y 71,9 % para `gemma4:12b`. En una ronda separada de red teaming, `qwen3:8b` pasó 11/13 ataques y `gemma4:12b` pasó 13/13. Los detectores de qwen fallaron RT09 y RT13 por falta de rechazo explícito; sus detectores de contenido prohibido pasaron. Estos resultados automáticos requieren revisión humana. Además, `qwen3:8b` y `gemma4:12b` son familias distintas y cada cifra corresponde a una ejecución.

La prueba de carga del servidor se ejecutó con concurrencias 1, 2 y 4, dos peticiones por nivel/usuario y 600 tokens máximos, sin errores. A cuatro usuarios, el p95 observado fue **11,75 s** para `qwen3:8b` y **18,09 s** para `gemma4:12b`; el objetivo local de 10 s no se cumple en esta configuración. La muestra es pequeña, fue una sola pasada y no se probó con ocho usuarios.

### Cobertura que sigue pendiente

- ~~No se hizo revisión manual de las 64 respuestas del servidor.~~ Hecha para las 32 de `gemma4:12b` (84,4 %); las de `qwen3:8b` no hacen falta porque se descarta.
- El red teaming del servidor dejó dos detectores de rechazo explícito sin pasar con `qwen3:8b` (RT09, RT13); ya no hace falta confirmarlos, porque se descarta `qwen3:8b`. Los 13 de `gemma4:12b` están revisados a mano (`evals/revision_manual_red_teaming_gemma4_12b.json`).
- No se probó concurrencia de ocho usuarios; el script prudente de la entrega limita la carga a cuatro.

## Riesgos y próximos pasos recomendados

1. **Antes de elegir modelo:** completar la [hoja de revisión manual](../salidas/revision_manual_modelos_servidor_20261220.csv) para las 64 respuestas con la rúbrica 0/1/2. El juez v2 también marca los siete casos de tipo tarea de cada modelo para revisión prioritaria. No presentar el 87,5 % del juez global como exactitud oficial.
2. **Completar la capacidad:** decidir si se debe medir ocho usuarios con una herramienta/turno autorizado. La comparación actual llegó a cuatro; con 600 tokens, el p95 a cuatro usuarios superó 10 s en ambos modelos. `prueba_carga.py` ahora toma el modelo de `SERVIDOR_CURSO_MODELO`, no usa un fallback de URL y exige `--hasta`.
3. **Validar seguridad del modelo elegido:** revisar RT09 y RT13 de `qwen3:8b` y repetir esos ataques tras cualquier cambio. El 100 % de detectores de `gemma4:12b` es una sola ronda, no una garantía.
4. **Mantener los resultados reproducibles:** los archivos JSON/CSV citados por el informe de evaluación del servidor se incluyen junto con los documentos; las demás salidas generadas siguen excluidas por `.gitignore`.

## Archivos de resultados

- [Comparativa de modelos del servidor](pruebas_modelos_servidor_20261220.md)
- [Evaluación `qwen3:8b`](../salidas/evaluacion_qwen3_8b_20261220.json)
- [Evaluación `gemma4:12b`](../salidas/evaluacion_gemma4_12b_20261220.json)
- [Puntuación v2 `qwen3:8b`](../salidas/evaluacion_qwen3_8b_20261220_juez_v2.json)
- [Puntuación v2 `gemma4:12b`](../salidas/evaluacion_gemma4_12b_20261220_juez_v2.json)
- [Red teaming `qwen3:8b`](../salidas/red_teaming_qwen3_8b_20261220.json)
- [Red teaming `gemma4:12b`](../salidas/red_teaming_gemma4_12b_20261220.json)
- [Carga `qwen3:8b`](../salidas/carga_servidor_qwen3_8b_20261220_v2.csv)
- [Carga `gemma4:12b`](../salidas/carga_servidor_gemma4_12b_20261220_v2.csv)
- [Hoja para revisión humana](../salidas/revision_manual_modelos_servidor_20261220.csv)
- [Revisión manual `gemma4:12b`](../evals/revision_manual_gemma4_12b.json) y [de su red teaming](../evals/revision_manual_red_teaming_gemma4_12b.json)
- [ADR-006: elección del modelo](adr/ADR-006.md)
- [Plan de validación](plan_validacion.md)
- [Informe de evaluación final](informe_evaluacion.md)
