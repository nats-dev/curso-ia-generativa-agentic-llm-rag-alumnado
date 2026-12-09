# Cuaderno de experimentos · R1 DevAssist

Práctica 3 (sesión 3). Equipo 1 · DevAssist.

**Entorno de medida:** portátil con AMD Ryzen 5 5500U, 16 GB de RAM y sin GPU dedicada. Ollama en local con `granite4:micro` (3,4B, Q4_K_M) y `qwen3:4b` (Q4_K_M; descargado después de la primera ronda de medidas y medido el 9/12/2026 en los experimentos 2 y 5). `gemma3:4b` no está descargado en este portátil y no hay acceso configurado al servidor compartido (`SERVIDOR_CURSO_URL`).

**Documentos de DevAssist:** `datos/atlantica/documentos/04_guia_estilo_python.md`, `datos/atlantica/documentos/05_arquitectura_referencia.md` y `datos/atlantica/codigo/tarifas/calculo.py`.

**Código:** ejercicios `sesion_03_llm_tokens_contexto/ejercicios/s03_ej*.py`. `pytest sesion_03_llm_tokens_contexto` da 22 pruebas en verde. Scripts de medida: los propios ejercicios ejecutados como programa y, para los documentos del reto, variantes que usan sus funciones.

---

## Experimento 1. Tokens en español, inglés, código y tablas

- **Hipótesis:** el español gasta más tokens por palabra que el inglés, y el código mucho más que la prosa por sus símbolos e identificadores. Los tres documentos de DevAssist juntos ocupan menos de 4.000 tokens.
- **Método:** usamos `comparar_textos` con `o200k_base`, contamos también con `cl100k_base` y medimos `prompt_eval_count` de `granite4:micro` con `num_predict=1`. A esa cifra le restamos los 30 tokens fijos de la plantilla de chat, que medimos enviando «Hola». El párrafo en inglés es la traducción del primer párrafo de la guía. El recuento es determinista y basta con una repetición.
- **Resultados:**

| Texto | Palabras | Tokens o200k | Tokens cl100k | Tok/palabra (o200k) | Tokens granite4:micro |
| --- | --- | --- | --- | --- | --- |
| Párrafo de la guía (es) | 26 | 36 | 43 | 1,38 | 43 |
| El mismo párrafo (en) | 24 | 32 | 33 | 1,33 | 33 |
| Código (40 primeras líneas de `calculo.py`) | 181 | 377 | 397 | 2,08 | 397 |
| Tablas de la arquitectura | 70 | 94 | 97 | 1,34 | 97 |
| Guía de estilo completa | 456 | 812 | 893 | 1,78 | 893 |
| Arquitectura completa | 352 | 554 | 637 | 1,57 | 637 |
| `calculo.py` completo | 183 | 381 | 401 | 2,08 | 401 |
| **Total de los tres documentos** | | **1.747** | | | **1.931** |

Coste estimado por petición: unos 2.250 tokens de entrada (documentos más pregunta) y 600 de salida.

| Precio (€/M entrada · salida) | Por petición | Mes con 40 peticiones/día | Mes con 200 peticiones/día |
| --- | --- | --- | --- |
| Modelo pequeño (0,40 · 1,60) | 0,0019 € | 1,64 € | 8,18 € |
| Modelo grande (3,00 · 15,00) | 0,0157 € | 13,85 € | 69,26 € |

- **Conclusión:**
  - El español gasta más que el inglés, sobre todo con el tokenizador de granite: 43 frente a 33 tokens, un 30 % más. Con `o200k` la diferencia es pequeña, porque su vocabulario incluye más fragmentos en español.
  - El código es lo más caro, con 2,08 tokens por palabra: los símbolos, la sangría y los `snake_case` se parten en muchos tokens. Para DevAssist es relevante, porque revisa código.
  - Los recuentos de granite coinciden exactamente con `cl100k_base`, así que podemos estimar sus tokens sin llamar al modelo. `o200k` lo subestima entre un 10 % y un 15 %.
  - Hasta en el escenario caro, el coste en un servicio de pago es bajo (menos de 70 €/mes con 200 peticiones al día). El motivo de usar modelos locales es la clasificación de los datos (código interno), no el coste.

## Experimento 2. Memoria de tres modelos con tres tamaños de contexto

- **Hipótesis:** los tres modelos caben en 16 GB con 8K de contexto. Con 32K, el de 8B ya no cabe, porque la caché KV crece de forma lineal con el contexto.
- **Método:** usamos `memoria_total_gb` con Q4_K_M y un margen del 10 %, y `cabe` con 16 GB de RAM menos 7 GB reservados. Arquitecturas usadas: granite4:micro con 40 capas y 8 cabezas KV de 64 (2560/40, según `ollama show`), qwen3:4b con 36 capas y 8×128, y un modelo de 8B con 32 capas y 8×128. Después contrastamos el cálculo con `ejemplos/04_memoria_del_modelo.py`, que lee la memoria real del modelo cargado en Ollama (`/api/ps`). Para qwen3:4b, con el mismo método: descargar el modelo de memoria, cargarlo con cada `num_ctx` y leer `/api/ps`.
- **Resultados (cálculo):**

| Modelo (Q4_K_M) | 4K | 8K | 32K | Contexto máximo en 16 GB |
| --- | --- | --- | --- | --- |
| granite4:micro (3,4B) | 2,43 GB (sí) | 2,77 GB (sí) | 4,84 GB (sí) | 81.920 |
| qwen3:4b | 3,08 GB (sí) | 3,70 GB (sí) | 7,41 GB (sí) | 43.008 |
| 8B (32 capas, GQA 8×128) | 5,47 GB (sí) | 6,02 GB (sí) | 9,32 GB (**no**) | 29.696 |

**Resultados (medición en Ollama, todo en CPU):**

| num_ctx | granite4:micro calculado | granite4:micro medido | qwen3:4b calculado | qwen3:4b medido |
| --- | --- | --- | --- | --- |
| 2.048 | — | 2,18 GB | — | 2,68 GB |
| 8.192 | 2,77 GB | 2,74 GB | 3,70 GB | 3,62 GB |
| 32.768 | 4,84 GB | 4,66 GB | 7,41 GB | 7,04 GB |

- **Conclusión:**
  - El cálculo acierta con un error inferior al 4 % en granite y al 6 % en qwen3 (siempre por exceso, por el margen del 10 %), así que la fórmula de los apuntes (pesos más caché KV más margen) sirve para decidir sin descargar el modelo.
  - Las cabezas pequeñas de granite (64 de dimensión) hacen que su caché KV sea la mitad de la de qwen3 por token. Por eso admite casi el doble de contexto. La medición lo confirma: de 8K a 32K, granite crece 1,9 GB y qwen3, 3,4 GB.
  - Un modelo de 8B cabe en el portátil con 8K de contexto, pero no con 32K.
  - En este portátil no hay GPU, de modo que la memoria no es el límite: lo es la velocidad (ver experimento 5).

## Experimento 3. La aguja en el pajar

- **Hipótesis:** cuando el texto supera `num_ctx`, Ollama trunca el principio del prompt. Una aguja al principio se pierde y una al final se encuentra. Con `num_ctx` suficiente se encuentra en cualquier posición, y la latencia crece con el número de tokens procesados.
- **Método:** a temperatura 0 y con `num_predict` 20, preguntamos por un código escondido (la aguja, «7342») en tres posiciones: principio (0), medio (0,5) y final (1), con `num_ctx` 2048 y 8192. Una repetición por combinación, ya que a temperatura 0 la respuesta es estable.
  - **3a:** `s03_ej3_aguja.py` con 50 y 400 frases de relleno.
  - **3b:** como pajar, nuestros documentos reales. Primero guía + arquitectura + `calculo.py`, y después esos tres más otros seis documentos del corpus (9 en total). La aguja va entre párrafos.
- **Resultados 3a (frases de relleno):**

| Frases | Posición | num_ctx | Tokens procesados | ¿Encontrada? | Segundos |
| --- | --- | --- | --- | --- | --- |
| 50 | 0 | 2048 | 992 | sí | 29,2 |
| 50 | 0 | 8192 | 992 | sí | 30,3 |
| 50 | 0,5 | 2048 | 992 | sí | 31,2 |
| 50 | 0,5 | 8192 | 992 | sí | 30,7 |
| 50 | 1 | 2048 | 992 | sí | 30,1 |
| 50 | 1 | 8192 | 992 | sí | 28,5 |
| 400 | 0 | 2048 | 1.026 | **no** (responde «1234») | 31,1 |
| 400 | 0 | 8192 | 7.423 | sí | 275,9 |
| 400 | 0,5 | 2048 | 1.026 | **no** (responde «1234») | 27,6 |
| 400 | 0,5 | 8192 | 7.423 | sí | 275,9 |
| 400 | 1 | 2048 | 1.026 | sí | 29,7 |
| 400 | 1 | 8192 | 7.423 | sí | 270,6 |

- **Resultados 3b (documentos de DevAssist):**

| Pajar | Posición | num_ctx | Tokens procesados | ¿Encontrada? | Segundos |
| --- | --- | --- | --- | --- | --- |
| Guía + arquitectura + `calculo.py` | 0 | 2048 | 2.004 | sí | 67,4 |
| Guía + arquitectura + `calculo.py` | 0 | 8192 | 2.004 | sí | 72,7 |
| Guía + arquitectura + `calculo.py` | 0,5 | 2048 | 2.004 | sí | 67,8 |
| Guía + arquitectura + `calculo.py` | 0,5 | 8192 | 2.004 | sí | 68,6 |
| Guía + arquitectura + `calculo.py` | 1 | 2048 | 2.004 | sí | 69,2 |
| Guía + arquitectura + `calculo.py` | 1 | 8192 | 2.004 | sí | 68,9 |
| 9 documentos | 0 | 2048 | 1.026 | **no** (responde «123456») | 35,7 |
| 9 documentos | 0 | 8192 | 6.674 | sí | 262,8 |
| 9 documentos | 0,5 | 2048 | 1.026 | **no** (responde «123456») | 34,3 |
| 9 documentos | 0,5 | 8192 | 6.674 | sí | 258,2 |
| 9 documentos | 1 | 2048 | 1.026 | sí | 34,4 |
| 9 documentos | 1 | 8192 | 6.674 | sí | 268,5 |

- **Conclusión:**
  - **Qué se pierde al superar `num_ctx`.** Cuando el texto no cabe, Ollama solo procesa unos 1.026 tokens, la mitad del contexto, y conserva el final del prompt (donde está la pregunta). Lo que se pierde es el principio. Por eso la aguja se pierde al principio y en el medio, y sobrevive al final.
  - **No avisa.** Ni Ollama ni el modelo indican que han recortado el texto. Además, el modelo no se abstiene: **inventa un código** («1234», «123456»). Es la alucinación por contexto truncado que vimos en la sesión 4.
  - **La posición no influye si el texto cabe.** Con 8192, granite encuentra la aguja en las 12 pruebas en que el texto cabe (6 de 3a y 6 de 3b), en cualquier posición. Con estas longitudes no observamos el efecto «perdido en el medio».
  - **Coste del contexto largo.** Pasar de unos 1.000 a unos 7.400 tokens multiplica la latencia por 9 (de 30 a 276 s). El tiempo lo domina el procesado del prompt en CPU.
  - **Nuestros tres documentos caben en 2048 por muy poco** (2.004 tokens). Con una pregunta algo más larga, o con el prompt de sistema, ya se truncarían.
  - **Contraste con la medición del equipo.** En la medición previa (`experimentos_resultados.json`, con 2048 y 4096) se perdió la aguja con 2048 y se encontró con 4096, lo que es coherente con estos resultados.

## Experimento 4. Diversidad de respuestas con tres temperaturas

- **Hipótesis:** con temperatura 0 todas las respuestas son iguales (diversidad 0,2 con n = 5). Con 1,5 son casi todas distintas. En preguntas con una sola respuesta correcta la diversidad sube menos que en tareas creativas.
- **Método:** usamos `experimento_temperatura` con n = 5, `max_tokens` 30 y temperaturas 0, 0,7 y 1,5, sin documentos en el contexto, sobre tres prompts:
  1. El nombre de un asistente logístico (el del enunciado).
  2. Una duda de la guía: «¿Qué longitud de línea usa black?». La respuesta correcta es 100.
  3. El nombre de un test de pytest que compruebe que `calcular_tarifa` rechaza un peso negativo.

  Diversidad = respuestas distintas / 5.
- **Resultados:**

| Prompt | t = 0 | t = 0,7 | t = 1,5 | Ejemplos con t = 1,5 |
| --- | --- | --- | --- | --- |
| Nombre de asistente | 0,4 | 0,4 | 0,8 | LogiMax, LogiMax, LogisMaster |
| Duda de la guía (sin contexto) | 0,4 | 1,0 | 1,0 | 40, 40, 4 |
| Nombre de un test | 0,2 | 0,4 | 0,8 | `test_calcular_tarifa_rechaza_peso_negativo`, `test_calcular_tarifa_peso_negativo` |

- **Conclusión:**
  - **La temperatura aumenta la variedad** en los tres prompts, de 0,2–0,4 a 0,8–1,0.
  - **Temperatura 0 no garantiza la misma respuesta.** En dos prompts obtuvimos 2 respuestas distintas de 5. En CPU y con la API compatible con OpenAI hay pequeñas variaciones numéricas. Para reproducibilidad estricta habrá que fijar también la semilla (`seed`).
  - **La hipótesis falló en la duda de la guía.** Sin la guía en el contexto, el modelo no sabe la respuesta y cada muestra inventa una cifra distinta («40», «4»; la correcta es 100). Por eso la diversidad sale máxima. Una diversidad alta en una pregunta factual es **una señal de que el modelo no sabe**, no de creatividad. Es otro argumento para usar RAG.
  - **Generar nombres de tests:** con 0,7 las variantes son razonables y todas válidas, así que es útil para proponer varias opciones.

## Experimento 5. Velocidad del portátil frente al servidor compartido

- **Hipótesis:** sin GPU, el portátil genera entre 5 y 15 tokens/s con granite4:micro. El servidor del curso es al menos 3 veces más rápido con un modelo mayor.
- **Método:** usamos `benchmark` con tres repeticiones más una llamada de calentamiento, `max_tokens` 200, temperatura 0 y el prompt «Explica en 150 palabras qué es la gestión de almacenes». El 9/12/2026 repetimos la medida con granite4:micro y qwen3:4b en la misma sesión, para compararlos en las mismas condiciones.
- **Resultados:**

| Motor | Modelo | Media (tokens/s) | Mínimo | Máximo |
| --- | --- | --- | --- | --- |
| Portátil (Ryzen 5 5500U, solo CPU) | granite4:micro | 11,8 | 11,0 | 12,6 |
| Portátil, segunda ronda (9/12) | granite4:micro | 9,9 | 9,3 | 10,2 |
| Portátil, segunda ronda (9/12) | qwen3:4b | 10,3 | 9,8 | 11,3 |
| Servidor del curso | — | *sin medir: no tenemos `SERVIDOR_CURSO_URL`* | | |

- **Conclusión:**
  - **El portátil cumple la hipótesis** (11,8 tokens/s): una respuesta de 200 tokens tarda unos 17 s, más el procesado del prompt. Con 2.000 tokens de documentos son otros ~70 s (experimento 3b). Es aceptable para pruebas, pero lento para revisar código de forma interactiva.
  - **qwen3:4b va a la misma velocidad que granite en este portátil** (10,3 frente a 9,9 tokens/s en la misma sesión). Pero la cifra engaña: qwen3 razona antes de contestar, y buena parte de esos 200 tokens son razonamiento interno que no se ve. A igual velocidad, tarda más en dar una respuesta útil (en la Práctica 2 ya se quedó sin respuesta visible con 800 tokens).
  - **Variación entre sesiones.** granite bajó de 11,8 a 9,9 tokens/s (un 16 %) en el mismo portátil y con el mismo protocolo. La carga del equipo y el modo de energía influyen: hay que comparar modelos en la misma sesión y medir el día de la demo.
  - **Diferencia con la comparativa de la sesión 2.** En la Práctica 2 se midieron 24,9 tokens/s con el mismo modelo, en otro portátil y con respuestas más cortas. La velocidad depende mucho del equipo: hay que medir en el portátil de la demo.
  - **Pendiente:** medir el servidor cuando el docente facilite la URL y la clave del equipo, y añadir aquí la fila.

---

## Decisiones para el asistente

1. **Modelo por defecto:** `granite4:micro` en local. Ocupa menos de 3 GB con 8K de contexto (exp. 2), encontró la aguja en todas las pruebas en que el texto cabía (exp. 3) y su tokenizador coincide con `cl100k`, lo que permite estimar los tokens sin llamar al modelo (exp. 1).
2. **`num_ctx`: 8192.** Nuestros tres documentos ya ocupan 2.004 tokens, al límite de 2048. Si se superan, el modelo pierde el principio del texto sin avisar e inventa la respuesta (exp. 3). 8192 deja sitio para prompt de sistema, fragmentos recuperados, el fichero que se revisa y la respuesta, por menos de 3 GB.
3. **Comprobar el tamaño antes de llamar al modelo:** contar los tokens del prompt y, si superan `num_ctx`, recortar los fragmentos menos relevantes o avisar. No hay que dejar que Ollama trunque en silencio.
4. **Temperatura:** 0 para dudas de la guía y revisión de código, con `seed` fija para que sea reproducible. 0,7 solo para proponer nombres o variantes de casos de prueba (exp. 4).
5. **Local frente a servidor:** el código y los documentos internos se procesan en local por su clasificación (Práctica 2). A 11,8 tokens/s y con ~30 s por cada 1.000 tokens de prompt, el portátil sirve para el desarrollo y la demo, pero no para evaluar 30 casos o más de forma repetida. Si el servidor resulta más rápido, las evaluaciones por lotes con datos sintéticos irán allí.
6. **Hace falta RAG.** Meter todo el corpus en el contexto no es viable: 9 documentos ya son 6.674 tokens y tardan unos 4,5 minutos por pregunta en CPU (exp. 3b). Sin la guía en el contexto, el modelo inventa (exp. 4). Recuperaremos solo los fragmentos relevantes (3–5 trozos, menos de 2.000 tokens) y citaremos la sección de la guía.
