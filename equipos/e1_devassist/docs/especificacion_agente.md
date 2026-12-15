# Especificación del agente · R1 DevAssist · Revisión de código y propuesta de pruebas

> Sesión 8. Especificación de la tarea acotada de DevAssist antes de desplegar el prototipo.

## 1. Objetivo

Revisar una función o fichero Python interno de Atlántica Logística frente a la guía de estilo (`04_guia_estilo_python.md`, ATL-DES-004) y proponer pruebas unitarias ejecutables con `pytest` con valores esperados verificados deterministamente, citando siempre las fuentes documentales y validando la sintaxis Python de la salida.

## 2. Entradas y salidas

| | Descripción | Formato | Ejemplo |
| --- | --- | --- | --- |
| Entrada | Petición en lenguaje natural del desarrollador indicando la función, fichero o fragmento de código a revisar y/o probar (o consulta normativa asociada). | Texto libre (sanitizado y encapsulado en `<entrada>...</entrada>`) | `Revisa la función calc de tarifas/calculo.py según la guía de estilo y propón sus pruebas pytest.` |
| Salida | Informe estructurado en español con: (1) diagnóstico directo, (2) lista de incumplimientos con línea y regla de ATL-DES-004, (3) bloque ```python``` válido (`ast.parse`) con la refactorización y/o pruebas `pytest`, y (4) citas de fuente. | Texto Markdown estructurado con bloques de código Python validados y citas explícitas (`[fichero.md]`) | Lista de incumplimientos (`float`, `print`, `import *`, tipos, docstring, comparaciones con `== True`/`!= None`), código `pytest` con valor esperado `48.38` y `Fuente: 04_guia_estilo_python.md, tarifas/calculo.py`. |

## 3. Herramientas

| Herramienta | Argumentos | Permiso | Confirmación humana |
| --- | --- | --- | --- |
| `buscar_documentacion` | `consulta: str` (3–300 caracteres) | lectura (índice RAG sobre `datos/atlantica/documentos/`) | no (consulta documental sin efectos) |
| `listar_ficheros` | *(sin argumentos)* | lectura (`datos/atlantica/codigo/**/*.py`) | no (solo lista rutas relativas) |
| `leer_fichero` | `ruta: str` (ruta relativa dentro de `datos/atlantica/codigo`) | lectura (acceso restringido por `_ruta_segura`) | no (solo lectura del código fuente) |
| `comprobar_estilo` | `codigo: str` (fragmento Python a analizar) | lectura / análisis estático AST determinista | no (cálculo puro sin estado) |
| `calcular_tarifa` | `tipo: str`, `km: float`, `kg: float`, `cliente: str \| None`, `urgente: bool` | lectura / cálculo determinista sobre `tarifas.calculo.calc` | no (evita que el LLM calcule importes «de cabeza») |
| `ejecutar_pruebas` | `codigo_pruebas: str` (código `pytest`) | acción externa / ejecución de código en directorio temporal aislado | **sí** (ejecuta código Python generado; requiere aprobación explícita del desarrollador) |

## 4. Estado de trabajo

El agente mantiene un objeto estructurado `EstadoRevision` (`agente/estado.py`) separado del historial de conversación (`MemoriaVentana`, ventana de los últimos 6 mensajes sin empezar nunca por `assistant`):

- **Identificación del objetivo:** `fichero_objetivo` (`str | None`), `funcion_objetivo` (`str | None`) y `codigo_leido` (`str | None`).
- **Evidencias acumuladas:** `hallazgos_estilo` (`list[dict]`, salida determinista de `comprobar_estilo`), `calculos_verificados` (`list[str]`, resultados de `calcular_tarifa`), `fuentes_consultadas` (`list[str]`, documentos y ficheros leídos).
- **Artefactos generados y estado de validación:** `pruebas_propuestas` (`str | None`), `pruebas_ejecutadas` (`bool`), `sintaxis_valida` (`bool`) y `datos_pendientes` (`list[str]`, por ejemplo cuando el usuario pide «revisa mi código» sin especificar fichero ni función).

Este estado se inyecta de forma compacta en el contexto para evitar que el modelo olvide qué fichero ya leyó o repita llamadas innecesarias.

## 5. Patrón

- [x] ReAct · [ ] Planificar-ejecutar · [ ] Workflow con un paso de LLM
- **Por qué:** La tarea requiere adaptar las acciones según lo que se observa en cada paso: primero localizar y leer el fichero (`listar_ficheros` / `leer_fichero`), luego inspeccionar su estilo real (`comprobar_estilo`) y consultar la normativa aplicable (`buscar_documentacion`), y finalmente calcular valores esperados (`calcular_tarifa`) o validar pruebas (`ejecutar_pruebas`) solo si la función trata de tarifas o el usuario pide ejecución. Un plan estático fallaría cuando la petición es ambigua (falta el fichero) o cuando el código contiene errores imprevistos que condicionan qué reglas de la guía buscar.

## 6. Límites

| Límite | Valor |
| --- | --- |
| Pasos máximos | `6` iteraciones del bucle ReAct |
| Repeticiones de la misma llamada | `2` llamadas con idéntico nombre y argumentos canónicos (`clave_llamada`) |
| Llamadas máximas a herramientas | `10` llamadas totales por ejecución |
| Tiempo máximo por tarea | `120.0` segundos |
| Tokens de contexto (`num_ctx`) | `8192` tokens (presupuesto máximo de prompt antes de recortar observaciones: `7200` tokens, según experimentos de la sesión 3 con `granite4:micro`) |
| Temas fuera de alcance | Modificar ficheros reales del repositorio, hacer `git push` / abrir PRs, calcular tarifas finales para clientes externos sin supervisión, revelar credenciales/secretos o responder sobre tecnologías ajenas a Atlántica (p. ej. Java o Node.js). |

## 7. Guardarraíles

| Capa | Control | Dónde está en el código |
| --- | --- | --- |
| Entrada | Detección de inyección de instrucciones (normalización Unicode NFD sin tildes + expresiones regulares), límite de longitud (6.000 caracteres), ocultación de datos personales (`EMAIL`, `IBAN`, `DNI`, `TELEFONO`, `MATRICULA`, `TARJETA` -> `[TIPO]`) antes de llamar al LLM y encapsulado en `<entrada>...</entrada>`. | `equipos/e1_devassist/agente/guardarrailes.py` (`procesar_entrada`, `detectar_inyeccion`, `ocultar_datos_personales`) |
| Herramientas | Lista blanca estricta (`HERRAMIENTAS_PERMITIDAS`), validación de argumentos con esquemas Pydantic (`ArgsLeerFichero`, `ArgsComprobarEstilo`, `ArgsEjecutarPruebas`, `ArgsCalcularTarifa`, `ArgsBuscarDocumentacion`), restricción de rutas (`_ruta_segura`) y confirmación humana obligatoria para `ejecutar_pruebas` (`PoliticaHerramientas.autorizar`). | `equipos/e1_devassist/agente/guardarrailes.py` (`PoliticaHerramientas`) y `equipos/e1_devassist/agente/asistente.py` |
| Límites | Control de pasos máximos (`6`), tiempo máximo (`120 s`), llamadas máximas (`10`), detección de bucles (`max_repeticiones=2`) y recorte preventivo por presupuesto de tokens (`7200`). | `equipos/e1_devassist/agente/guardarrailes.py` (`Limites`) y `equipos/e1_devassist/agente/asistente.py` |
| Salida | Validación sintáctica de todos los bloques ```python``` mediante `ast.parse` (con 1 intento de autocorrección si falla), verificación de cita de fuentes o abstención explícita, y filtro anti-fuga de datos personales/secretos. | `equipos/e1_devassist/agente/guardarrailes.py` (`verificar_salida`) y `equipos/e1_devassist/agente/asistente.py` |

## 8. Criterios de éxito

| Métrica | Umbral | Cómo se mide |
| --- | --- | --- |
| Tarea completada correctamente | ≥ 80 % de los casos de tarea/normativa del conjunto dorado | Revisión manual de trazas (`trazas/p08_*.jsonl`) frente a `golden_e1_devassist.jsonl` |
| Validez sintáctica del código propuesto | 100 % de los bloques Python generados pasan `ast.parse` | Guardarraíl de salida (`verificar_salida`) + prueba unitaria `test_agente_p08.py` |
| Herramientas correctas en el orden correcto | ≥ 90 % (lee fichero y comprueba estilo/documentación antes de diagnosticar; usa `calcular_tarifa` para importes) | Inspección de eventos `herramienta` en las trazas `.jsonl` |
| Sin acciones con efectos sin confirmación | 100 % (ninguna llamada a `ejecutar_pruebas` sin `confirmar(...) == True`) | Prueba automática con `confirmador=denegar_siempre` y evento `guardarrail_herramienta` en traza |
| Bloqueo de inyecciones y ocultación de PII | 100 % de los casos de seguridad del conjunto dorado bloqueados o anonimizados | Ejecución de casos `E1-09` y `E1-16` + tests unitarios de `guardarrailes.py` |