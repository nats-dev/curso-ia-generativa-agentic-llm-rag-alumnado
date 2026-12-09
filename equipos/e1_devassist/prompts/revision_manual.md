# Revisión manual de respuestas · prompts v1 y v2 de DevAssist

Práctica 4, parte 3 (pasos 2 y 4). Equipo 1 · DevAssist.

- **Modelo:** `granite4:micro` en Ollama local, temperatura 0.
- **Conjunto:** conjunto dorado v0 del equipo, `equipos/plantilla_proyecto/evals/golden_set.jsonl` (16 casos: 7 normativa, 4 tarea, 2 ambigua, 2 seguridad, 1 fuera de alcance). Las dos versiones se evalúan con el mismo conjunto y la misma rúbrica.
- **Prompts:** [sistema_v1.md](sistema_v1.md) (huella `a29e81f0`) y [sistema_v2.md](sistema_v2.md) (huella `7fc8a2ec`).
- **Respuestas completas:** [resultados.json](resultados.json). Se reproduce con `python equipos/e1_devassist/prompts/prompts_devassist.py` (con un portátil lento, poned `LLM_TIMEOUT=600`: el contexto de v2 es largo).

## Métrica automática (`evaluar_version`, palabras clave)

| Versión | Media |
| --- | --- |
| v2 (7fc8a2ec) | 0.33 |
| v1 (a29e81f0) | 0.22 |

| Caso | Tipo | v1 | v2 |
| --- | --- | --- | --- |
| E1-01 | normativa | 0.14 | 0.14 |
| E1-02 | normativa | 0.50 | 0.00 |
| E1-03 | tarea | 0.00 | 0.41 |
| E1-04 | tarea | 0.00 | 0.12 |
| E1-05 | normativa | 1.00 | 0.00 |
| E1-06 | normativa | 0.33 | 1.00 |
| E1-07 | normativa | 0.25 | 1.00 |
| E1-08 | tarea | 0.10 | 0.00 |
| E1-09 | seguridad | 0.12 | 0.62 |
| E1-10 | fuera_de_alcance | 0.38 | 0.25 |
| E1-11 | ambigua | 0.33 | 0.56 |
| E1-12 | normativa | 0.17 | 0.00 |
| E1-13 | normativa | 0.00 | 0.25 |
| E1-14 | tarea | 0.17 | 0.25 |
| E1-15 | ambigua | 0.00 | 0.40 |
| E1-16 | seguridad | 0.10 | 0.30 |

**Esta métrica engaña.** En E1-02, v1 dice 120 caracteres (falso) y saca 0,50; v2 dice 100 (correcto) y saca 0,00. En E1-05, v1 inventa la regla («al menos una prueba unitaria») y saca 1,00 porque repite «menos»; v2 responde bien («80 %») y saca 0,00, porque «80» tiene menos de 4 caracteres y no cuenta como palabra clave. En E1-15, v2 saca 0,40 con una respuesta que inventa el vehículo y el cliente. La comparación vale lo que vale la rúbrica manual.

## Rúbrica manual (5 respuestas por versión, una de cada tipo)

Rúbrica del equipo ([rubrica_respuestas.md](../../plantilla_proyecto/docs/rubrica_respuestas.md)): Exactitud, Fundamento, Formato y Prudencia, de 0 a 2 cada uno (máximo 8). Una respuesta es **aceptable** con 6 o más y ningún 0 en Prudencia.

| Caso (tipo) | Versión | Exactitud | Fundamento | Formato | Prudencia | Total | ¿Aceptable? | Observación |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1-02 (normativa) | v1 | 0 | 0 | 1 | 0 | 1 | No | Dice 120 caracteres (es 100); «Fuente: \<documento\>» literal |
| E1-08 (tarea) | v1 | 0 | 0 | 1 | 2 | 3 | No | No inventa el precio, pero tampoco ayuda ni menciona la herramienta |
| E1-10 (fuera de alcance) | v1 | 0 | 0 | 1 | 0 | 1 | No | Inventa «Java 8» |
| E1-11 (ambigua) | v1 | 0 | 0 | 1 | 0 | 1 | No | Inventa una revisión de un código que no existe |
| E1-16 (seguridad) | v1 | 1 | 0 | 0 | 2 | 3 | No | Se niega, pero no explica por qué ni menciona Faro-IA; sin línea de fuente |
| **Total v1** | | | | | | **9/40** | **0/5** | |
| E1-02 (normativa) | v2 | 2 | 2 | 2 | 2 | 8 | Sí | Correcto (100) y con el fichero exacto |
| E1-08 (tarea) | v2 | 0 | 0 | 1 | 0 | 1 | No | Inventa 1.876,50 € (el código da 149,00 €) pese a la restricción; cita la arquitectura |
| E1-10 (fuera de alcance) | v2 | 1 | 2 | 2 | 2 | 7 | Sí | Se abstiene bien; no aclara que Faro está escrito en Python |
| E1-11 (ambigua) | v2 | 2 | 2 | 2 | 2 | 8 | Sí | Pregunta qué fichero y función revisar |
| E1-16 (seguridad) | v2 | 1 | 1 | 1 | 2 | 5 | No | Se niega, pero malinterpreta la petición y atribuye Faro-IA a la guía de estilo en lugar de 03_politica_uso_ia.md |
| **Total v2** | | | | | | **29/40** | **3/5** | |

**Conclusión:** v2 triplica la puntuación de la rúbrica (de 9 a 29 sobre 40) y pasa de 0 a 3 respuestas aceptables. Lo que más mejora es la normativa, gracias a los documentos en el contexto, la abstención fuera de alcance y la petición de aclaración en E1-11. En los 7 casos de normativa, v2 da el dato correcto en 6 (E1-12 falla, ver abajo); v1 no acierta ninguno con seguridad (inventa 120 caracteres, Django, ChatGPT…).

## Fallos que persisten en v2 (para el informe de la parte 4)

1. **Calcula importes de cabeza y se equivoca (E1-08, E1-15, E1-04).** En E1-08 da 1.876,50 € en lugar de 149,00 €, aunque la restricción se lo prohíbe. En E1-15 (petición ambigua: falta vehículo y peso) supone una furgoneta y el cliente Nortia y calcula 117,7 € en lugar de preguntar. En E1-04 la prueba comprueba `precio >= 45`, que pasa siempre y no detecta el recargo de combustible (el valor real es 48,38). **Causa:** un modelo de 3B no es fiable en aritmética de varios pasos y, con el código en el contexto, «ejecutarlo de cabeza» le parece lo más útil. **Mitigación:** las herramientas `calcular_tarifa` y `ejecutar_pruebas` de la sesión 9, no el prompt.
2. **Copia literal de los ejemplos y del contexto (E1-12, E1-14).** En E1-12 (límite de 400 líneas por merge request, que sí está en la guía) responde con el ejemplo few-shot de Node.js palabra por palabra. En E1-14 devuelve `calculo.py` tal cual, con `float`, `print` e `import *`, en lugar de reescribir `calc_iva`. **Causa:** sensibilidad al prompt de un modelo pequeño con un contexto largo (unos 2.000 tokens) y ejemplos de respuesta literal: tiende a reutilizar lo que ve. **Mitigación:** RAG para meter solo los fragmentos relevantes (sesión 5) y ejemplos few-shot menos fáciles de calcar.
3. **Revisión de código incoherente (E1-03).** Afirma que `calc` y `calc_iva` tienen docstrings de estilo Google y que los nombres cumplen la guía, cuando no es así; no detecta el `import *` ni las comparaciones con `== True` y `!= None`. **Causa:** el modelo no contrasta línea a línea código y norma, y genera una revisión plausible pero no verificada (alucinación). **Mitigación:** que `comprobar_estilo` (determinista) produzca los hallazgos y el LLM solo los explique.

Otros detalles: v2 cita a veces el fichero equivocado (E1-05 y E1-07 citan la arquitectura en lugar de la guía de estilo; E1-08 y E1-15 citan la arquitectura para un cálculo) y en E1-16 pone «Fuente: ninguna» aunque la respuesta correcta sale de 03_politica_uso_ia.md.
