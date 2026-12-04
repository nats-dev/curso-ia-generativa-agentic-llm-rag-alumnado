# Cuaderno de experimentos · R1 DevAssist

Práctica 3 (sesión 3). Equipo 1 · DevAssist.

**Entorno de medida:** portátil con AMD Ryzen 5 5500U, 16 GB de RAM y sin GPU dedicada. Ollama en local con `granite4:micro` (3,4B, Q4_K_M). `qwen3:4b` y `gemma3:4b` no están descargados en este portátil y no hay acceso configurado al servidor compartido (`SERVIDOR_CURSO_URL`).

**Documentos de DevAssist:** `datos/atlantica/documentos/04_guia_estilo_python.md`, `datos/atlantica/documentos/05_arquitectura_referencia.md` y `datos/atlantica/codigo/tarifas/calculo.py`.

**Código:** ejercicios `sesion_03_llm_tokens_contexto/ejercicios/s03_ej*.py`. `pytest sesion_03_llm_tokens_contexto` da 22 pruebas en verde.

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
- **Método:** usamos `memoria_total_gb` con Q4_K_M y un margen del 10 %, y `cabe` con 16 GB de RAM menos 7 GB reservados. Arquitecturas usadas: granite4:micro con 40 capas y 8 cabezas KV de 64 (2560/40, según `ollama show`), qwen3:4b con 36 capas y 8×128, y un modelo de 8B con 32 capas y 8×128. Después contrastamos el cálculo con `ejemplos/04_memoria_del_modelo.py`, que lee la memoria real del modelo cargado en Ollama.
- **Resultados (cálculo):**

| Modelo (Q4_K_M) | 4K | 8K | 32K | Contexto máximo en 16 GB |
| --- | --- | --- | --- | --- |
| granite4:micro (3,4B) | 2,43 GB (sí) | 2,77 GB (sí) | 4,84 GB (sí) | 81.920 |
| qwen3:4b | 3,08 GB (sí) | 3,70 GB (sí) | 7,41 GB (sí) | 43.008 |
| 8B (32 capas, GQA 8×128) | 5,47 GB (sí) | 6,02 GB (sí) | 9,32 GB (**no**) | 29.696 |

**Resultados (medición de granite4:micro en Ollama, todo en CPU):**

| num_ctx | Calculado | Medido |
| --- | --- | --- |
| 2.048 | — | 2,18 GB |
| 8.192 | 2,77 GB | 2,74 GB |
| 32.768 | 4,84 GB | 4,66 GB |

- **Conclusión:**
  - El cálculo acierta con un error inferior al 4 %, así que la fórmula de los apuntes (pesos más caché KV más margen) sirve para decidir sin descargar el modelo.
  - Las cabezas pequeñas de granite (64 de dimensión) hacen que su caché KV sea la mitad de la de qwen3 por token. Por eso admite casi el doble de contexto.
  - Un modelo de 8B cabe en el portátil con 8K de contexto, pero no con 32K.
  - En este portátil no hay GPU, de modo que la memoria no es el límite: lo es la velocidad (ver experimento 5).

## Experimento 3. La aguja en el pajar

- **Hipótesis:** cuando el texto supera `num_ctx`, Ollama trunca el principio del prompt. Una aguja al principio se pierde y una al final se encuentra. Con `num_ctx` suficiente se encuentra en cualquier posición, y la latencia crece con el número de tokens procesados.
- **Método:**
  - Ejecutamos `s03_ej3_aguja.py` con 50 y 400 frases, en las posiciones 0, 0,5 y 1, y con `num_ctx` 2048 y 8192, a temperatura 0.
  - Repetimos la prueba con nuestros documentos reales como pajar: primero guía + arquitectura + `calculo.py`, después los mismos documentos más otros seis del corpus. La aguja se inserta entre párrafos.
- **Resultados:** *pendientes. La ejecución sigue en curso en CPU y las tablas se añadirán en el siguiente commit.*
- **Conclusión:** *pendiente de los datos.*

## Experimento 4. Diversidad de respuestas con tres temperaturas

- **Hipótesis:** con temperatura 0 todas las respuestas son iguales (diversidad 0,2 con n = 5). Con 1,5 son casi todas distintas. En preguntas con una sola respuesta correcta, como la longitud de línea de la guía, la diversidad sube menos que en tareas creativas.
- **Método:** usamos `experimento_temperatura` con n = 5 y temperaturas 0, 0,7 y 1,5 sobre tres prompts: el del enunciado (nombre de un asistente), una duda de la guía y la propuesta del nombre de un test de pytest.
- **Resultados:** *pendientes.*
- **Conclusión:** *pendiente de los datos.*

## Experimento 5. Velocidad del portátil frente al servidor compartido

- **Hipótesis:** sin GPU, el portátil genera entre 5 y 15 tokens/s con granite4:micro. El servidor del curso es al menos 3 veces más rápido con un modelo mayor.
- **Método:** usamos `benchmark` con tres repeticiones más una llamada de calentamiento y un prompt de 150 palabras.
- **Resultados:** *pendientes. Para medir el servidor falta añadir `SERVIDOR_CURSO_URL`, `SERVIDOR_CURSO_CLAVE` y `SERVIDOR_CURSO_MODELO` al `.env`.*
- **Conclusión:** *pendiente de los datos.*

---

## Decisiones para el asistente (provisionales)

1. **Modelo por defecto:** `granite4:micro` en local. Cabe de sobra (menos de 3 GB con 8K) y su tokenizador coincide con `cl100k`, lo que facilita estimar los tokens.
2. **`num_ctx`: 8192.** Guía, arquitectura y un fichero de código suman unos 1.950 tokens, sin contar la pregunta, el prompt de sistema ni la respuesta. Con 2048 ya no caben. Con 8K queda margen para revisar un fichero mediano sin superar los 3 GB de RAM.
3. **Temperatura:** 0 para responder dudas de la guía y para la revisión de código, que debe ser reproducible. Entre 0,5 y 0,7 solo para proponer nombres o casos de prueba. Se confirmará con el experimento 4.
4. **Local frente a servidor:** el código y los documentos internos se procesan en local por su clasificación. El servidor queda para evaluaciones por lotes y para comparar con un modelo mayor, una vez medido en el experimento 5.
5. **¿Contexto o RAG?** Los tres documentos de DevAssist caben hoy en el contexto, pero el asistente tiene que crecer al resto del repositorio de Faro y a más guías, y eso no cabe en 8K. Además, el código es lo que más tokens consume. Por eso **necesitamos RAG**, también para citar la sección exacta de la guía.
