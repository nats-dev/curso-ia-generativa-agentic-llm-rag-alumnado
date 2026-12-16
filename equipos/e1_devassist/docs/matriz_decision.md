# Matriz de decisión tecnológica · R1 DevAssist

> Sesión 10. Matriz ponderada generada con el ejercicio 4 (`tabla`), en `evals/matriz_decision_p10.py`. Los pesos se justifican por las necesidades del cliente, no por preferencia del equipo.

## 1. Opciones

| Opción | Descripción breve |
| --- | --- |
| Sin framework | Agente ReAct propio de las sesiones 8 y 9 (`agente/asistente.py`): un solo bucle con las 6 herramientas |
| LangGraph | Usar LangGraph «completo»: agentes prediseñados (`create_react_agent`, `ToolNode`), herramientas y mensajes de LangChain, `interrupt` y *checkpointer* para la confirmación humana |
| LlamaIndex | Agente y RAG de LlamaIndex (`FunctionAgent`, `QueryEngineTool`) sobre el índice de documentación |
| LangGraph + núcleo propio | **Lo implementado en `agente/flujo.py`**: `StateGraph` solo para orquestar los roles. Los contratos, el `Registro`, la política de confirmación, los guardarraíles y las trazas son nuestros y no dependen del framework |

## 2. Pesos y su justificación

| Criterio | Peso (1-5 → normalizado) | Por qué pesa esto en Atlántica |
| --- | --- | --- |
| simplicidad | 3 → 0,17 | ATL-ARQ-005 §1 (arquitectura hexagonal): «la lógica de negocio no depende de frameworks». DevAssist lo mantiene un equipo pequeño, y cada pieza de más es mantenimiento. |
| control | 4 → 0,22 | Todo modelo se usa a través de la pasarela de Faro-IA (ATL-ARQ-005 §4). Los agentes no actúan sin aprobación humana explícita y registrada (ATL-IA-003 §5). Necesitamos decidir exactamente qué prompt y qué herramientas ve cada paso. |
| depuracion | 4 → 0,22 | ATL-ARQ-005 §1.4: «observabilidad desde el inicio: métricas, trazas y registros estructurados». Con `granite4:micro` los fallos son frecuentes (registro de errores de la P8), así que localizar dónde empieza un error es el día a día. |
| rag | 1 → 0,06 | La tarea es revisar código y proponer pruebas. La recuperación solo cubre las preguntas normativas, y ya funciona con el índice de las sesiones 6 y 7. |
| multiagente | 2 → 0,11 | Hay tres roles y un bucle de corrección. Un grafo con estado ayuda, pero el flujo es pequeño. |
| ecosistema | 1 → 0,06 | No podemos usar integraciones externas: los datos internos solo se procesan en Faro-IA (ATL-IA-003 §2). |
| estabilidad | 3 → 0,17 | ATL-ARQ-005 §2: cualquier tecnología fuera de la pila estándar exige un ADR aprobado por la Oficina de Arquitectura. Un cambio de API rompe el servicio y hay que justificarlo de nuevo. |

## 3. Puntuaciones (1 a 5) y evidencia

| Criterio | Sin framework | LangGraph | LlamaIndex | LangGraph + núcleo propio | Evidencia (comparativa, documentación, prueba) |
| --- | --- | --- | --- | --- | --- |
| simplicidad | 5 | 3 | 2 | 4 | Sin dependencias nuevas frente a añadir `langgraph`. La combinación usa solo `StateGraph` y tiene menos líneas que el agente (437 frente a 472, [comparativa §2](comparativa_frameworks.md#2-resultados)). LangGraph completo arrastra además LangChain. |
| control | 5 | 4 | 2 | 5 | En la combinación cada rol tiene su prompt, sus esquemas y su lista blanca (`test_cada_rol_solo_tiene_sus_herramientas`, `test_el_analista_no_puede_ejecutar_pruebas`). Los agentes prediseñados de LangGraph y LlamaIndex fijan su propio bucle y su propio prompt. |
| depuracion | 3 | 4 | 2 | 5 | Traza por rol, nodos que se prueban por separado (18 pruebas deterministas en `tests/test_flujo_p10.py`) y el fallo de convergencia localizado en un solo nodo ([comparativa §4](comparativa_frameworks.md#4-un-fallo-depurado-en-cada-versión)). En el agente sin framework, el fallo de E1-11 hubo que reconstruirlo leyendo toda la traza. |
| rag | 3 | 2 | 5 | 3 | Nuestro buscador de las sesiones 6 y 7 ya cumple. LlamaIndex es el que más ofrece en ingesta y recuperación, pero aquí pesa poco. |
| multiagente | 2 | 5 | 3 | 5 | El bucle verificador → generador con máximo es una arista condicional (`siguiente_tras_verificador`). Sin framework, habría que programarlo a mano dentro del bucle ReAct. |
| ecosistema | 2 | 4 | 4 | 4 | Documentación y comunidad amplias en LangGraph y LlamaIndex. Las integraciones no se pueden aprovechar por la política de IA. |
| estabilidad | 5 | 3 | 2 | 4 | La combinación solo depende de la parte más estable de LangGraph 1.x (`StateGraph`, `add_conditional_edges`, reductores). Las API prediseñadas y LlamaIndex cambian más entre versiones. |

## 4. Matriz ponderada

Salida de `python equipos/e1_devassist/evals/matriz_decision_p10.py`:

| Criterio | Peso | Sin framework | LangGraph | LlamaIndex | LangGraph + núcleo propio |
|---|---|---|---|---|---|
| simplicidad | 0.17 | 5 | 3 | 2 | 4 |
| control | 0.22 | 5 | 4 | 2 | 5 |
| depuracion | 0.22 | 3 | 4 | 2 | 5 |
| rag | 0.06 | 3 | 2 | 5 | 3 |
| multiagente | 0.11 | 2 | 5 | 3 | 5 |
| ecosistema | 0.06 | 2 | 4 | 4 | 4 |
| estabilidad | 0.17 | 5 | 3 | 2 | 4 |
| **Total** | 1.00 | 3.94 | 3.67 | 2.39 | 4.50 |

Ranking: `[('LangGraph + núcleo propio', 4.5), ('Sin framework', 3.94), ('LangGraph', 3.67), ('LlamaIndex', 2.39)]`

**Sensibilidad.** La puntuación de depuración de la combinación es la más discutible. Si la bajamos a 4, la misma que LangGraph, su total queda en 4,28 y sigue primera. «Sin framework» solo puntúa más que la combinación en simplicidad y estabilidad, así que solo gana si la depuración y el multiagente casi no cuentan. Con la depuración a 1 y el multiagente a 0, queda 4,46 frente a 4,31. Eso contradiría la exigencia de trazas de ATL-ARQ-005 §1.4.

## 5. Decisión

| Elemento | Valor |
| --- | --- |
| Opción elegida | **LangGraph + núcleo propio** (`StateGraph` como orquestador; contratos, guardarraíles y trazas propios), con un nodo enrutador que mande las preguntas normativas y de tarifa (E1-08) al agente ReAct de la P9 |
| ADR | [`docs/adr/ADR-004.md`](adr/ADR-004.md) |
| Qué haría cambiar la decisión | Que la Oficina de Arquitectura no apruebe una dependencia fuera de la pila estándar (volveríamos al agente sin framework con el bucle de verificación programado a mano). Que LangGraph rompa `StateGraph` en una versión menor. O que el proyecto final pase a ser sobre todo RAG, y entonces se reevaluaría LlamaIndex. |
