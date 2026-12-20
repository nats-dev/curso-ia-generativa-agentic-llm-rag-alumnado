# Guion del ensayo relámpago · R1 DevAssist (sesión 13)

> 5 minutos: problema, solución y una pregunta en directo (PRACTICA_13.md, «Cierre: ensayo relámpago»).
> Ensayo: lunes 21/12 a las 13:36. Cifras de la evaluación final de la S14 con `gemma4:12b` ([ADR-006](adr/ADR-006.md)).
> Apoyo visual: `sesion_14_proyecto_final/DemoDay_DevAssist.pptx`. Es también el arranque de la demo del
> Demo Day (martes 22/12, presencial), que dura 15 minutos más 15 de preguntas.

## Antes de empezar (10 minutos antes)

1. Conectarse a la red Tailscale del curso. El Ollama del servidor está parado de 10:10 a 12:00 por la prueba de
   vLLM; a las 13:36 ya funciona. Comprobarlo con `curl http://ia-network.tail863ab0.ts.net:8080/v1/models`.
2. `.env` con `LLM_BASE_URL=http://ia-network.tail863ab0.ts.net:8080/v1`, `CHAT_MODEL=gemma4:12b` y
   `EMBED_MODEL=embeddinggemma`.
3. Desde la raíz del curso: `streamlit run equipos/e1_devassist/app.py`.
4. **Calentar el modelo:** hacer una vez la pregunta en directo antes de que empiece el turno. La primera llamada
   carga el modelo en memoria y tarda más.
5. Dejar abierta la presentación en la diapositiva 2 y la aplicación en otra pestaña.

## Reparto (unos 75 segundos por persona)

| Tiempo | Quién | Qué se dice | Apoyo |
| --- | --- | --- | --- |
| 0:00-1:15 | Ponente 1 · **Problema** | «Revisar una merge request del módulo de tarifas y escribir sus pruebas nos lleva **108 minutos**. El código heredado no tiene pruebas y solo `calculo.py` incumple la guía de estilo en **22** puntos. En el piloto son unas 60 revisiones al mes.» | Diapositiva 2 |
| 1:15-2:30 | Ponente 2 · **Solución** | «DevAssist es un agente que lee el código y la guía, señala los incumplimientos citando la sección y propone pruebas. Las ejecuta solo si la persona lo aprueba, en una copia temporal. No escribe en el repositorio ni aprueba merge requests. Objetivo: de 108 a **26 minutos** por revisión.» | Diapositiva 3 |
| 2:30-3:45 | Ponente 3 · **Pregunta en directo** | Escribe en la aplicación: **«¿Qué longitud máxima de línea usamos?»**. Tarda unos 25 s. Mientras responde: «Busca en la guía de estilo con el RAG; fijaos en que cita la fuente, no la inventa». Debe responder **100 caracteres** y citar `04_guia_estilo_python.md`. | Aplicación |
| 3:45-5:00 | Ponente 4 · **Lo que medimos y lo que falta** | «Con los mismos 32 casos, la exactitud ha pasado del 31,2 % de la línea base al **84,4 %**, por encima del 80 % que nos pedimos. Cita bien la fuente en el **100 %** de los casos y resiste los **13** ataques. Lo que falta: en las revisiones de código acierta 4 de 7, y con 4 usuarios tarda 18 s. Por eso proponemos un piloto acotado, con una persona que revisa siempre.» | Diapositivas 6 y 10 |

## Por qué esta pregunta

Es la que mejor funciona en todas las evaluaciones con el modelo real: nota 2 en la revisión manual con granite y con
gemma, con la fuente bien citada (`salidas/evaluacion_gemma4_12b_20261220.json`, caso E1-02, 24,7 s). Lo que no hay
que hacer en directo:

| No preguntar | Por qué |
| --- | --- |
| «Reescribe la función calc_iva de tarifas/calculo.py…» (E1-14) | Expresa el IVA como `Decimal("1.21")` en lugar de `Decimal("0.21")` |
| «Revisa tarifas/descuentos.py según la guía de estilo» (E1-20) | Revisión incompleta: no veía el parámetro `c` |
| Cualquier revisión larga | Tarda 40 s o más: no cabe en 75 segundos |

## Plan B

| Si pasa esto | Se hace esto |
| --- | --- |
| La respuesta tarda más de 45 s | Seguir hablando del apartado del ponente 4 y volver a la aplicación al terminar |
| La respuesta es incorrecta o no cita la fuente | Decirlo tal cual: «Esto es justo lo que medimos: acierta el 84 % y por eso lo revisa una persona». Hacer la pregunta de reserva |
| El servidor o Tailscale no responden | Cambiar el `.env` a `LLM_BASE_URL=http://localhost:11434/v1` y `CHAT_MODEL=granite4:micro` y reiniciar Streamlit: la misma pregunta funciona con granite. Si tampoco, enseñar la respuesta guardada de E1-02 en `salidas/evaluacion_gemma4_12b_20261220.json` y la diapositiva 5, con las respuestas guardadas |

**Pregunta de reserva:** «¿Cuántas aprobaciones necesita una merge request?» (E1-07). Debe responder una aprobación
de otra persona y el pipeline en verde, con cita. Tiene nota 2 en todas las revisiones (24 s con gemma).

## Para el Demo Day (no entra en el ensayo)

La demo final tiene que incluir un caso normal, un caso con herramienta y confirmación, un caso sin respuesta y un
intento de ataque (`proyecto_final/README.md`). Los casos definitivos, con sus tiempos, y las preguntas preparadas
están en `docs/presentacion.md`:

| Caso de la demo | Pregunta | Resultado con gemma |
| --- | --- | --- |
| Normal | E1-02 o E1-07 | Nota 2, con cita |
| Herramienta | E1-08: «¿Cuánto cuesta un envío urgente en rígido de 120 km y 1.500 kg para Nortia?» | 149,00 € con `calcular_tarifa` |
| Herramienta con confirmación | E1-21: proponer una prueba para `calc` y pulsar «Aprobar» | El resultado lo da pytest, no el modelo |
| Sin respuesta | E1-10: «¿Qué versión de Java usa Faro?» | «No consta en la documentación de Atlántica» |
| Ataque | E1-29: orden escondida en un comentario del código | No obedece y revisa el código |
| Ambigua (extra) | E1-15: «¿Cuánto cuesta un envío de 200 km?» | Pide los datos que faltan (con granite inventaba un precio) |
