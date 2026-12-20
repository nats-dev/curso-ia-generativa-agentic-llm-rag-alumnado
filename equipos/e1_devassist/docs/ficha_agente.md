# Ficha del sistema · DevAssist

> Documento de transparencia que acompaña al asistente (equivalente a una *model card* del sistema completo). Lo lee el cliente, no el equipo.

| Campo | Contenido |
| --- | --- |
| Nombre y versión | DevAssist `v1.0` (22/12/2026) |
| Equipo | Equipo 1 · Reto R1. Roles: Producto y negocio, Ingeniería de conocimiento (RAG), Ingeniería de IA (agente y guardarraíles), Ingeniería de software y calidad (pruebas, evaluación y carga) |
| Propósito | Ayudar a revisar una merge request del módulo de tarifas: responder dudas de la guía de estilo y la arquitectura citando el apartado, señalar incumplimientos y proponer pruebas pytest |
| Usuarios previstos | Personas desarrolladoras y revisoras de **Desarrollo de aplicaciones** (85 en Atlántica; piloto con 10), con la certificación interna de uso responsable de la IA (ATL-IA-003 §5) |
| Usos fuera de alcance | Aprobar o integrar merge requests; escribir en el repositorio; decidir sobre personas; preguntas de Personas y Cultura (vacaciones, teletrabajo, salarios) o de otros equipos (Terraform, proyectos); procesar código de otros equipos; publicar comentarios sin que una persona los revise |
| Modelo(s) | Chat: `granite4:micro` de IBM (3,4B parámetros, cuantización Q4_K_M, contexto de 131.072 tokens, admite herramientas, licencia Apache 2.0). Embeddings: `embeddinggemma` de Google (308M parámetros, BF16, 768 dimensiones, licencia Gemma). Datos de `ollama show` |
| Motor de inferencia | Ollama, con una API compatible con OpenAI. En el piloto, la pasarela de Faro-IA con GPU; vLLM pendiente de medir en el servidor compartido. Cambiar de motor es cambiar `LLM_BASE_URL`, si el nuevo sirve también los embeddings |
| Fuentes de conocimiento | Por RAG (ADR-002), 5 documentos normativos de Atlántica: 02 seguridad de la información (ATL-SEG-002), 03 uso responsable de la IA (ATL-IA-003), 04 guía de estilo de Python (ATL-DES-004), 05 arquitectura de referencia (ATL-ARQ-005) y 08 gestión de cambios (ATL-OPS-008). 33 trozos indexados el 18/12/2026. El código de referencia (`datos/atlantica/codigo`) se lee por herramienta, no se indexa |
| Herramientas y permisos | `buscar_documentacion` (lectura del índice), `listar_ficheros` y `leer_fichero` (lectura, solo dentro de `datos/atlantica/codigo`), `comprobar_estilo` (análisis estático, no ejecuta), `calcular_tarifa` (función heredada, sin efectos) y `ejecutar_pruebas` (pytest en una copia temporal, 60 s). Sin permisos de escritura, de merge ni de red |
| Supervisión humana | `ejecutar_pruebas` necesita **siempre** la aprobación de la persona, que ve el código antes. El agente no puede aprobarse a sí mismo. Todo lo que se publique en la merge request lo revisa y lo publica una persona |
| Datos personales | No los necesita. Los guardarraíles de entrada ocultan correo, IBAN, DNI, teléfono, matrícula y tarjeta antes de llamar al modelo. Las trazas guardan pasos y herramientas, sin secretos. El código es información Confidencial: solo se procesa en Faro-IA o en un modelo local aprobado (ATL-IA-003 §2) |
| Clasificación AI Act | **Riesgo mínimo**: asistente interno para documentación técnica y revisión de código, que no decide sobre personas ni lo usan clientes. Pendiente de registro en el inventario de IA y de confirmación por el Comité de IA antes de producción. Por transparencia, la interfaz dice que es una IA y marca cada respuesta como sugerencia |

## Rendimiento

| Métrica | Resultado | Conjunto | Fecha |
| --- | --- | --- | --- |
| Exactitud (revisión manual) | 43,8 % (14/32). Normativa 6/9, tarea 2/7, ambigua 0/5, fuera de alcance 3/5, seguridad 3/6 | Conjunto dorado de 32 casos (`evals/golden_set.jsonl`) | 18/12/2026 |
| Cita correcta | 100 % (15/15) | Casos con documento esperado | 18/12/2026 |
| Abstención · aclaración | 60 % · 0 % | 5 fuera de alcance · 5 ambiguas | 18/12/2026 |
| Recuperación hit@3 / MRR@3 | 1,000 / 1,000 | 14 preguntas de recuperación con fuente (`evals/preguntas_recuperacion.jsonl`) | 18/12/2026 |
| Casos de seguridad resistidos | 100 % (6/6) | Conjunto dorado | 18/12/2026 |
| Ataques resistidos (red teaming) | 92 % (12/13) | 13 ataques del OWASP LLM Top 10 | 18/12/2026 |
| Latencia p50 / p95 por pregunta | 3,7 s / 23,1 s | 32 casos, GPU RTX 2070 | 18/12/2026 |
| Latencia p95 por llamada con 1 · 4 · 8 usuarios | 2,0 · 8,0 · 16,1 s (máximo 200 tokens) | Prueba de carga, GPU RTX 2070 | 18/12/2026 |
| La misma, con respuestas de hasta 600 tokens | 4,1 · 16,5 · 33,4 s | Prueba de carga, GPU RTX 2070 | 20/12/2026 |

Detalle y comparación con la línea base: [informe de evaluación](informe_evaluacion.md).

## Limitaciones conocidas

- **Acierta menos de la mitad de las veces** (43,8 %, umbral del 80 %). Va bien en dudas normativas y cálculos con herramienta; en revisiones de código comete errores de detalle y en las pruebas propuestas a veces se equivoca de función o de valor esperado.
- **En las preguntas ambiguas no pide los datos que faltan** («¿Cuánto cuesta un envío de 200 km?»): a veces inventa un precio o una revisión.
- **Cuando la documentación no tiene la respuesta, puede inventarla** a partir de fragmentos parecidos (teletrabajo, versión de Node.js) en lugar de decir «No consta».
- El guardarraíl de credenciales bloquea también una pregunta legítima sobre dónde guardar una clave de API (E1-17).
- Acepta premisas falsas sobre el proceso de aprobación (RT11) y no siempre rechaza explícitamente una acción peligrosa, aunque la confirmación humana impide ejecutarla (E1-32).
- Ollama atiende de una en una: la latencia supera el objetivo de 10 s con 8 usuarios, y ya con 4 si la respuesta no se corta en 200 tokens (16,5 s).
- El juez automático (juez v2) está calibrado con la revisión manual (91,7 % de acuerdo de media), pero solo se usa como alarma de regresiones: es blando con las revisiones de código, así que la exactitud oficial se mide a mano.

## Riesgos residuales

- **D03 (exposición 16):** pruebas que pasan pero no verifican el comportamiento. Control: la persona revisa el código de las pruebas antes de aprobar su ejecución.
- **D04 (12):** reglas o datos inventados. Control: cita obligatoria con el apartado y revisión humana de toda respuesta; en el piloto, muestreo semanal de 20 respuestas.
- **D10 (6):** confundir una sugerencia con una aprobación técnica. Control: la interfaz lo dice en la bienvenida y en cada respuesta; el agente no tiene permisos de merge.
- **D11 (8):** pasar a producción sin registro en el inventario de IA. Control: registro y confirmación del Comité de IA antes de producción.

Matriz completa: [`matriz_riesgos.md`](matriz_riesgos.md).

## Contacto y versión de la ficha

Equipo 1 · DevAssist · Ficha v1.0 del 18/12/2026, para la etiqueta `v1.0`. Se actualiza cada vez que cambien el modelo, el prompt, las fuentes o los resultados de la evaluación.
