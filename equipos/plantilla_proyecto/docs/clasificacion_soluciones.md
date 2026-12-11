# Clasificación de soluciones: chatbot con RAG, workflow o agente

> Sesión 7 · Equipo 1 · Reto R1 · DevAssist

Hemos aplicado el criterio del apartado 7.4: **el sistema más simple que resuelva el problema**. Solo elegimos un agente cuando los pasos no se pueden prever antes de empezar.

| N.º | Situación | Solución | Patrón (7.4) | Justificación |
| --- | --- | --- | --- | --- |
| 1 | Responder a la plantilla dudas sobre la política de teletrabajo | **Chatbot con RAG** | Ninguno: pregunta → recuperación → respuesta | Siempre se hace lo mismo: buscar en un documento y responder con la cita. No hay acciones ni pasos variables. |
| 2 | Cada viernes, generar el informe de estado a partir de las actas, con la estructura fija de la metodología | **Workflow** | Encadenamiento | El proceso se conoce y se repite: extraer de cada acta → agregar por proyecto → redactar con la plantilla. Se programa una vez y es predecible. Una persona de la PMO revisa el informe antes de enviarlo. |
| 3 | Investigar por qué el pipeline de Faro falla de forma intermitente, consultando registros, cambios recientes y documentación | **Agente** | Agente con herramientas de solo lectura (ReAct) | El siguiente paso depende de lo que se encuentra: un error en el registro lleva a un cambio concreto, y ese cambio a su documentación. No se puede fijar el orden de antemano. Las herramientas son de solo lectura y el diagnóstico lo valida una persona. |
| 4 | Clasificar los correos de clientes y enviar cada uno al equipo correspondiente | **Workflow** | Enrutador | El LLM solo clasifica entre categorías fijas, y el código hace el envío. Los correos de baja confianza van a una bandeja manual. |
| 5 | Atender una petición de entorno que puede venir incompleta, incumplir la política o requerir aprobación del CAB | **Agente** | Agente con herramientas y aprobación humana | El camino cambia en cada petición: pedir los datos que faltan, validar la política, proponer alternativas, estimar el coste. El agente nunca aplica cambios: registra la solicitud para que el CAB la apruebe. |
| 6 | Traducir al inglés la guía de estilo | **Workflow** | Encadenamiento (por secciones) | Es una tarea de una sola vez: traducir cada sección, revisar la terminología con un glosario y montar el documento. No hace falta ni chatbot ni agente. Lo revisa una persona antes de publicarlo. |
| 7 | Revisar una merge request desde tres puntos de vista (estilo, seguridad y pruebas) y combinar las observaciones | **Workflow** | Paralelización + agregación | Los tres puntos de vista son fijos e independientes: tres revisiones en paralelo y un paso final que las combina y quita duplicados. El estilo lo comprueba `comprobar_estilo` (determinista). El LLM explica y prioriza. |
| 8 | Redactar una historia de usuario y revisarla contra la definición de preparado hasta que la cumpla | **Workflow** | Evaluador-optimizador | Un paso genera y otro evalúa contra la lista de la definición de preparado. Se repite hasta que cumple o hasta 3 iteraciones. El bucle está acotado y el criterio de parada es explícito. |

## Resumen

- **1 chatbot con RAG**, **5 workflows** y **2 agentes**.
- Solo las situaciones 3 y 5 justifican un agente: en las dos el camino depende de lo que se va encontrando (registros, datos que faltan, política).
- Incluso en esas, el agente **no actúa sin una persona**: en la 3 la persona valida el diagnóstico, y en la 5 la aprobación es del CAB.

## Relación con DevAssist

Los casos 7 y 8 se parecen a lo que hará DevAssist al revisar código y proponer pruebas. La decisión para nuestro asistente está en [`ficha_patron_agente.md`](ficha_patron_agente.md).
