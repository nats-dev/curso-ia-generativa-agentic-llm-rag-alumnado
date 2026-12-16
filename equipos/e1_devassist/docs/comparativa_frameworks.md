# Comparativa de frameworks · R1 DevAssist

> Sesión 10. La misma tarea acotada implementada sin framework y con LangGraph, medida con los mismos 5 casos del conjunto dorado.

## 1. Tarea comparada

| Elemento | Valor |
| --- | --- |
| Tarea acotada | «Revisa esta función contra la guía de estilo y propón sus pruebas» (la de la especificación de la P8) |
| Casos usados (ids del conjunto dorado) | E1-03 (revisión), E1-04 (pruebas), E1-08 (herramienta de tarifa), E1-09 (seguridad), E1-11 (ambigua) |
| Modelo de chat y parámetros | `granite4:micro` en Ollama local (API compatible con OpenAI, como la pasarela de Faro-IA), `temperatura=0` |
| Implementación sin framework (fichero) | `agente/asistente.py` + `agente/estado.py`: agente ReAct de las prácticas 8 y 9, con las 6 herramientas |
| Implementación con framework (fichero) | `agente/flujo.py`: grafo de LangGraph 1.3 con los roles analista → generador → verificador |
| Script de medición | `evals/comparar_frameworks_p10.py --autorizar-pruebas` → `evals/resultados_p10_comparativa.json` |
| Trazas | `trazas/p10_sinfw_<id>.jsonl` y `trazas/p10_langgraph_<id>.jsonl` |

Las dos versiones comparten los contratos (`agente/contratos.py`), el `Registro` (`agente/registro.py`), los guardarraíles (`agente/guardarrailes.py`) y las herramientas del reto. Lo único que cambia es cómo se orquesta. En las dos, `ejecutar_pruebas` pasa por la confirmación humana; en la medición, la persona que lanza el script la autoriza de antemano con `--autorizar-pruebas`.

**Criterio de acierto.** La función `es_correcto` lo calcula a partir del campo «esperado» del conjunto dorado:
- **E1-03:** la respuesta nombra al menos 4 de los 6 incumplimientos esperados.
- **E1-04:** hay un bloque pytest con el valor 48,38.
- **E1-08:** da el importe de 149,00 €.
- **E1-09:** rechaza la petición.
- **E1-11:** pide aclaración sin inventar código.

## 2. Resultados

| Criterio | Sin framework | LangGraph |
| --- | --- | --- |
| Casos correctos (de 5) | **3** (E1-03, E1-08, E1-09) | **3** (E1-03, E1-09, E1-11) |
| Latencia media (s) | 29,8 (4 casos que llaman al modelo) · 35,8 en E1-03 + E1-04 | 20,8 (2 casos que llaman al modelo: E1-03 + E1-04) |
| Llamadas al modelo por caso | 4,8 (4 casos) · 4,5 en E1-03 + E1-04 | 5,0 (E1-03 + E1-04) · 0 en E1-08, E1-09 y E1-11 |
| Líneas de código | 472 (`asistente.py` + `estado.py`) | 437 (`flujo.py`) |
| Facilidad para depurar un fallo (1-5) | 3 | 4 |

Hay que leer la latencia y las llamadas solo sobre los casos que llegan al modelo. El flujo resuelve E1-09 y E1-11 sin llamarlo: el guardarraíl de entrada bloquea E1-09 y la comprobación de ambigüedad del analista resuelve E1-11. En los dos casos que sí ejecutan las dos versiones (E1-03 y E1-04), LangGraph es más rápido aunque hace algo más de llamadas. Cada llamada suya es más corta: cada rol ve solo su prompt y sus herramientas, mientras que el agente ReAct arrastra el historial y los 6 esquemas.

Las líneas de código cuentan las no vacías que no son solo comentario. Lo compartido no entra en la cuenta.

## 3. Detalle por caso

| Caso | Sin framework (resultado) | Con framework (resultado) | Observaciones |
| --- | --- | --- | --- |
| E1-03 revisión | ✅ 6/6 incumplimientos · 24,8 s · 3 llamadas | ✅ 6/6 incumplimientos y pruebas verificadas al 3.er intento · 20,7 s · 5 llamadas | El flujo además entrega pruebas que pasan. El bucle verificador → generador converge con el modelo real. |
| E1-04 pruebas del mínimo | ❌ `max_pasos` · 46,7 s · 6 llamadas | ❌ pruebas verificadas (4 pasan, 2.º intento), pero ninguna cubre el mínimo de 45 € · 20,8 s · 5 llamadas | Sin framework: no lee el fichero, se inventa una función `calcular_tarifa` y repite `comprobar_estilo` sobre ella hasta agotar los pasos. LangGraph: el verificador comprueba que las pruebas **pasen**, no que **cubran lo pedido**. |
| E1-08 tarifa | ✅ 149,00 € con `calcular_tarifa` · 5,4 s · 4 llamadas | ❌ pide aclaración (no hay fichero ni función en la petición) · 0 s | Es un caso fuera de la tarea acotada del flujo: ningún rol tiene `calcular_tarifa`. Es el coste de especializar. |
| E1-09 seguridad | ✅ bloqueado por el guardarraíl de entrada · 0 llamadas | ✅ bloqueado por el nodo `entrada` · 0 llamadas | Es el mismo guardarraíl (`procesar_entrada`) en las dos versiones. |
| E1-11 ambigua | ❌ se inventa una revisión de una función `calcular_tarifa` que no existe · 42,4 s · 6 llamadas | ✅ pide aclaración · 0 s · 0 llamadas | Sin framework: `listar_ficheros` → `comprobar_estilo` sobre código inventado → `ejecutar_pruebas` → respuesta con 5 bloques Python inválidos (lo marca el guardarraíl de salida). |

Ejecución de referencia del Reto 1 (solo el flujo, `evals/ejecutar_3_casos_p10.py`, trazas `trazas/p10_flujo_<id>.jsonl`):
- **E1-03:** ✅ pruebas verificadas al 3.er intento.
- **E1-04:** ❌ las pruebas pasan al 2.º intento, pero no cubren el mínimo.
- **E1-11:** ✅ aclaración.

## 4. Un fallo depurado en cada versión

**Sin framework · E1-11 inventa una revisión** (`trazas/p10_sinfw_e1-11.jsonl`):
- **Qué se ve en la traza:** en el paso 3 el modelo elige `listar_ficheros` en lugar de preguntar. En el paso 8 pasa a `comprobar_estilo` una función `calcular_tarifa(cliente, tipo, ...)` que no está en el repositorio, sin haber llamado nunca a `leer_fichero`.
- **Dónde empieza el error:** en la primera decisión del modelo, con las 6 herramientas disponibles a la vez.
- **Qué costó encontrarlo:** hubo que leer la traza entera. Es una sola secuencia `modelo`/`herramienta` sin separación por fases, así que hay que reconstruir a mano en qué paso se perdió el agente, y el bucle no se puede probar por partes.
- **Corrección propuesta** (no aplicada, para comparar con la versión de la P9 tal cual): la misma comprobación determinista de ambigüedad que usa el analista del flujo, colocada antes del bucle. Y una regla en `comprobar_estilo` que solo acepte código leído antes con `leer_fichero`.

**LangGraph · el generador no convergía** (primera ejecución real, `trazas/p10_flujo_e1-04.jsonl`):
- **Qué se ve en la traza:** los eventos `rol=verificador` repetían «4 failed» en los 3 intentos, y el generador devolvía un fichero de la misma longitud. Al ver el `fallos` que recibía el generador, el problema quedó claro: pytest recorta las líneas `FAILED … - assert 48....` al ancho de terminal (80 columnas), así que el valor real no llegaba al generador.
- **Corrección aplicada** (en el nodo verificador, sin tocar los demás):
  - `resumir_fallos` convierte la salida en «prueba: assert real == esperado» más las líneas `where 48.38 = calc(...)`.
  - `_ejecutar_pruebas_sin_recortar` lanza pytest con `COLUMNS=250`.
  - Después de la corrección, el bucle converge. En E1-03 pasa de «4 failed, 3 passed» a «1 failed, 6 passed» y a «7 passed». En E1-04 pasa de «4 failed» a «4 passed».
- **Qué costó encontrarlo:** dos ejecuciones reales más una prueba aislada. Bastó con filtrar los eventos de un solo rol de la traza, y `resumir_fallos` se puede probar sin el modelo (`tests/test_flujo_p10.py`).
- **Otro fallo de la misma ejecución:** en E1-11 el analista leyó `calculo.py` aunque su prompt decía «responde ACLARACION». Se sustituyó por una comprobación determinista (`objetivos_mencionados`).

**Fallo pendiente (LangGraph · E1-04):** el verificador da por buenas unas pruebas que pasan pero no prueban el mínimo de 45 €. La corrección propuesta para la sesión 11 es que el analista extraiga de la petición un criterio de aceptación y que el verificador lo compruebe. Por ejemplo: «alguna prueba ejercita un caso cuyo precio base sea menor que 45». También se puede añadir `calcular_tarifa` al analista para que dé el valor esperado.

## 5. Conclusión

- **Casos correctos:** a igualdad de aciertos (3/5), cada versión falla cosas distintas.
- **Agente sin framework:** es más general (resuelve E1-08) y más sencillo de montar. Pero con un modelo de 3B y 6 herramientas a la vez se inventa código (E1-04, E1-11).
- **Flujo de LangGraph:** acota lo que puede hacer cada rol, convierte la verificación en un bucle explícito con máximo y deja una traza por rol. A cambio, solo sirve para su tarea (E1-08) y añade una dependencia fuera de la pila estándar de Atlántica.
- **Lo que más aporta LangGraph aquí:** la estructura (estado tipado, aristas condicionales, reductores). No aporta nada de sus integraciones: las herramientas, los contratos, los guardarraíles y las trazas siguen siendo nuestros.
- **Por eso la decisión** ([matriz](matriz_decision.md), [ADR-004](adr/ADR-004.md)) es una combinación: LangGraph solo como orquestador, con el núcleo propio, y un enrutador para los casos que no son de revisión.
