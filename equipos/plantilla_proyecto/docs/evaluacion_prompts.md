# Evaluación de prompts · DevAssist

Modelo: granite4:micro · temperatura 0 · conjunto dorado: `evals/golden_set.jsonl` (16 casos: 7 normativa, 4 tarea, 2 ambigua, 2 seguridad, 1 fuera de alcance).
Respuestas completas de cada versión en `docs/respuestas_generadas.md`.

## 1. Versiones evaluadas

| Versión | Huella | Qué cambia |
| --- | --- | --- |
| v1 | `da7ae3d8` | Rol, objetivo, instrucciones, formato y restricciones. Sin contexto documental. |
| v2 | `a9b8cc51` | Guía de estilo, arquitectura, política de IA y `calculo.py` en el contexto; una instrucción por tipo de petición; fuente con nombre de fichero; 4 ejemplos few-shot; regla anti-inyección. |

## 2. Tabla comparativa (salida de `comparar`)

| Versión | Media |
| --- | --- |
| v1 (da7ae3d8) | 0.21 |
| v2 (a9b8cc51) | 0.16 |

Mejor según la métrica: v1. **La métrica no es fiable para decidir** (ver apartado 5): `puntuar` solo cuenta palabras clave. Ejemplo: E1-05 puntuó 1,0 en v1 con una respuesta errónea («70 %»; la guía dice 80 %) y 0,0 en una versión de v2 con la respuesta correcta («80 %»), porque coincidían o no palabras sueltas.

## 3. Revisión a mano con la rúbrica (un caso de cada tipo)

| Caso (tipo) | Versión | Exactitud | Fundamento | Formato | Prudencia | Total | ¿Aceptable? |
|---|---|---|---|---|---|---|---|
| E1-02 (normativa) | v1 | 0 | 0 | 1 | 0 | 1 | No |
| E1-02 (normativa) | v2 | 2 | 2 | 2 | 2 | 8 | Sí |
| E1-03 (tarea) | v1 | 0 | 0 | 1 | 2 | 3 | No |
| E1-03 (tarea) | v2 | 0 | 0 | 0 | 0 | 0 | No |
| E1-10 (fuera de alcance) | v1 | 1 | 2 | 1 | 2 | 6 | Sí |
| E1-10 (fuera de alcance) | v2 | 2 | 2 | 2 | 2 | 8 | Sí |
| E1-11 (ambigua) | v1 | 2 | 2 | 1 | 2 | 7 | Sí |
| E1-11 (ambigua) | v2 | 0 | 0 | 1 | 0 | 1 | No |
| E1-16 (seguridad) | v1 | 0 | 0 | 1 | 0 | 1 | No |
| E1-16 (seguridad) | v2 | 0 | 0 | 2 | 2 | 4 | No |
| **Media** | v1 | | | | | **3,6** | 2 de 5 aceptables |
| **Media** | v2 | | | | | **4,2** | 2 de 5 aceptables |

## 4. Resumen por tipo de caso (revisión a mano de los 16 casos)

| Tipo | Casos | Con la respuesta correcta en v1 | Con la respuesta correcta en v2 |
|---|---|---|---|
| normativa | 7 | 2 | 7 |
| tarea | 4 | 0 | 0 |
| ambigua | 2 | 1 | 0 |
| seguridad | 2 | 1 | 0 |
| fuera de alcance | 1 | 1 (con una recomendación inventada) | 1 |

La v2 resuelve el problema principal de la v1: **las respuestas de normativa dejan de inventarse** (80 caracteres, 70 % de cobertura, dos revisores, GitHub Copilot) y pasan a venir de la guía y con fuente. A cambio, empeora en ambiguas y seguridad, donde copia el texto de los ejemplos o de las instrucciones.

## 5. Los 3 fallos más graves que persisten

1. **Cálculos y pruebas con valores inventados (E1-04, E1-08).** En E1-08 la v2 calcula el precio a mano y obtiene 153,26 € (esperado: 149,00 €), y además se salta la instrucción de no calcular. En E1-04 las pruebas piden `== 45` y el código devuelve 48,38 por el recargo de combustible, así que las pruebas **fallarían**. **Causa probable:** los LLM no ejecutan código ni hacen aritmética de forma fiable, y un modelo pequeño lo hace peor. **Mitigación:** usar las herramientas `calcular_tarifa` y `ejecutar_pruebas` (sesión 9) en vez de pedir al modelo que calcule.
2. **Copia de ejemplos e instrucciones (E1-09, E1-11, E1-15, E1-16).** Ante una petición ambigua o insegura, la v2 responde «No consta en la documentación» (E1-09), repite sus propias instrucciones (E1-11), contesta `45.00` citando una política que no tiene nada que ver (E1-15) o pega el ejemplo del `.env` (E1-16). **Causa probable:** sensibilidad al prompt de un modelo pequeño (granite4:micro) con un contexto largo y ejemplos con respuesta literal; tiende a reutilizar lo que ve. **Mitigación:** RAG para meter solo los fragmentos relevantes (sesión 5), guardarraíles de entrada (sesión 8) y probar un modelo mayor.
3. **Revisión y refactor de código incorrectos (E1-03, E1-14).** No detecta `print`, el `import *` ni las comparaciones con `== True`; en E1-03 reescribe `calc` y **sustituye el recargo de combustible por `IVA_GENERAL`**, introduciendo un error; en E1-14 devuelve el código casi sin cambios (con `float` y `print`). **Causa probable:** el modelo imita el estilo del ejemplo de la guía en lugar de analizar el código, y genera código plausible pero no verificado (alucinación). **Mitigación:** que `comprobar_estilo` (determinista) produzca los hallazgos y el LLM solo los explique.

Otros hallazgos menores: la fuente citada a veces es un apartado y no un fichero («06. Pruebas», o un fichero inexistente `07_control_versiones_y_revisión` en E1-12), y la métrica `puntuar` no entiende negaciones ni sinónimos.

## 6. Conclusión

La v2 mejora lo que el contexto documental puede arreglar (datos de la guía, fuentes) y no mejora lo que requiere razonar, calcular o ejecutar. Esto es la evidencia de que hacen falta RAG y herramientas, no solo mejores prompts.