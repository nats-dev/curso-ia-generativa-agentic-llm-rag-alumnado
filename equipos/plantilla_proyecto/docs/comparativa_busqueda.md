# Comparativa de estrategias de búsqueda de DevAssist

## Alcance

El conjunto está en `evals/preguntas_recuperacion.jsonl`. Incluye 15
preguntas: 5 con palabras iguales o muy próximas, 5 parafraseadas, 3 con
códigos o siglas y 2 sin fuente. Solo las 13 preguntas con fuente intervienen
en las métricas.

Las fuentes RAG son las cinco aprobadas por el ADR-002:

- `02_politica_seguridad_informacion.md`
- `03_politica_uso_ia.md`
- `04_guia_estilo_python.md`
- `05_arquitectura_referencia.md`
- `08_procedimiento_gestion_cambios.md`

No se indexan documentos ajenos al ámbito de DevAssist.

## Resultados medidos

La latencia se obtuvo con `medir` de la sesión 2, repitiendo la ejecución
completa de cada consulta tres veces y calculando la media.

| Configuración | Hit@1 | Hit@3 | MRR | Fallos | Latencia media |
|---|---:|---:|---:|---|---:|
| BM25 | 0.846 | 0.923 | 0.885 | P07 | 0.0002 s |
| Semántica por secciones | 1.000 | 1.000 | 1.000 | — | 0.0169 s |
| Híbrida RRF k=60 | 0.846 | 0.923 | 0.872 | P07 | 0.0173 s |
| Semántica 500 caracteres | 1.000 | 1.000 | 1.000 | — | 0.0170 s |
| Híbrida RRF k=10 + 500 caracteres | 0.846 | 0.923 | 0.872 | P07 | 0.0172 s |

Las dos preguntas sin fuente no forman parte del cálculo numérico. P07 es el
único fallo observado con el conjunto difícil final.

## Análisis de fallos

P07 («¿Cómo organizo las carpetas de un microservicio nuevo?») falló en BM25
y en las dos variantes híbridas dentro del top-3. La consulta parafrasea
«estructura de un servicio» como «carpetas de un microservicio nuevo», mientras
el documento usa «dominio», «aplicación», «adaptadores» y «tests». Es un fallo
principalmente de **vocabulario**. La búsqueda semántica encontró el documento
correcto en primer lugar.

P08 («¿De qué trata ATL-ARQ-005?») ya no es un fallo. Se corrigió la
indexación incluyendo el código `codigo` del front matter en el texto de cada
trozo. Así las consultas por identificador pueden compararse léxicamente y no
depender solo de la proximidad semántica.

No aparecen fallos de troceado ni ambigüedad en el conjunto medido: las
secciones recuperadas contienen el apartado correcto y las consultas con fuente
tienen una respuesta verificable.

## Decisión

Se selecciona **semántica persistente por secciones**. Alcanza 1.000 en Hit@1,
Hit@3 y MRR, conserva citas por apartado exigidas por el ADR-001 e incorpora
los códigos del front matter en el texto indexado.

Las variantes semánticas empatan esta muestra, pero la semántica por secciones
mantiene la menor modificación frente a la arquitectura y evita multiplicar
fragmentos. Las híbridas RRF se descartan para la configuración ganadora:
obtienen 0.846 Hit@1 y 0.923 Hit@3 en esta muestra. El apoyo léxico desplaza
P07 al recuperar documentos irrelevantes.
