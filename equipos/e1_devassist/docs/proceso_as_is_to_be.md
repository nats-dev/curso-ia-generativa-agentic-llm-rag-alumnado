# Proceso AS-IS / TO-BE · DevAssist (R1)

> Sesión 11 · Revisión de una merge request y preparación de pruebas unitarias. Los tiempos son una
> estimación inicial para un cambio pequeño en una función Python; no son una medición observada del
> equipo y deben validarse con una revisión real.
> Las tablas, los diagramas y la comparación salen del modelo en código (`Proceso`/`Paso` del
> ejercicio 1) de `evals/proceso_backlog_p11.py`; `tests/test_proceso_backlog_p11.py` comprueba que
> el documento y el código coinciden.

## 1. Proceso

| Elemento | Valor |
| --- | --- |
| Proceso | Revisar una función Python de una merge request y preparar sus pruebas |
| Desde / hasta | Desde recibir la petición de revisión hasta publicar el resultado en la merge request |
| Quién lo hace hoy | Persona revisora del equipo de Desarrollo de aplicaciones |
| Fuentes de los tiempos | Desglose de tareas de una revisión pequeña; estimación de planificación, no telemetría |

## 2. AS-IS

| Paso | Responsable | Tipo | Minutos |
| --- | --- | --- | ---: |
| Recibir la merge request e identificar fichero y función | Persona revisora | manual | 3 |
| Abrir el diff y leer el código relacionado | Persona revisora | manual | 15 |
| Localizar las reglas de estilo y arquitectura aplicables | Persona revisora | manual | 10 |
| Revisar tipos, nombres, errores y convenciones | Persona revisora | manual | 20 |
| Determinar casos normales, límites y errores | Persona revisora | manual | 15 |
| Escribir las pruebas pytest | Persona revisora | manual | 20 |
| Ejecutar las pruebas y observar el resultado | Persona revisora | manual | 10 |
| Interpretar fallos y ajustar las pruebas | Persona revisora | manual | 10 |
| Redactar y publicar los comentarios de revisión | Persona revisora | manual, control humano | 5 |
| **Total** |  |  | **108** |

```mermaid
flowchart LR
    P1["Recibir la merge request e identificar fichero y función · Persona revisora · 3 min"]
    P2["Abrir el diff y leer el código relacionado · Persona revisora · 15 min"]
    P3["Localizar las reglas de estilo y arquitectura aplicables · Persona revisora · 10 min"]
    P4["Revisar tipos, nombres, errores y convenciones · Persona revisora · 20 min"]
    P5["Determinar casos normales, límites y errores · Persona revisora · 15 min"]
    P6["Escribir las pruebas pytest · Persona revisora · 20 min"]
    P7["Ejecutar las pruebas y observar el resultado · Persona revisora · 10 min"]
    P8["Interpretar fallos y ajustar las pruebas · Persona revisora · 10 min"]
    P9["Redactar y publicar los comentarios de revisión · Persona revisora · 5 min ✋"]
    P1 --> P2
    P2 --> P3
    P3 --> P4
    P4 --> P5
    P5 --> P6
    P6 --> P7
    P7 --> P8
    P8 --> P9
```

## 3. TO-BE con DevAssist

| Paso | Responsable | Tipo | Minutos |
| --- | --- | --- | ---: |
| Indicar fichero, función y objetivo de la revisión | Persona revisora | manual | 3 |
| Leer el fichero solicitado dentro del repositorio permitido | Herramienta `leer_fichero` | automatico | 1 |
| Recuperar la guía de estilo y la arquitectura aplicables | RAG de DevAssist | automatico | 1 |
| Contrastar el código con reglas deterministas y explicar hallazgos | DevAssist | ia | 2 |
| Proponer casos y redactar pruebas pytest | DevAssist | ia | 3 |
| Revisar hallazgos y código de pruebas; aprobar o rechazar su ejecución | Persona revisora | manual, control humano | 8 |
| Si se aprueba, ejecutar las pruebas en una copia temporal del código de referencia | Herramienta `ejecutar_pruebas` | automatico | 1 |
| Resumir resultados y señalar fuentes y limitaciones | DevAssist | ia | 2 |
| Validar la respuesta antes de trasladar comentarios a la merge request | Persona revisora | manual, control humano | 5 |
| **Total** |  |  | **26** |

```mermaid
flowchart LR
    P1["Indicar fichero, función y objetivo de la revisión · Persona revisora · 3 min"]
    P2[["Leer el fichero solicitado dentro del repositorio permitido · Herramienta leer_fichero · 1 min"]]
    P3[["Recuperar la guía de estilo y la arquitectura aplicables · RAG de DevAssist · 1 min"]]
    P4(["Contrastar el código con reglas deterministas y explicar hallazgos · DevAssist · 2 min"])
    P5(["Proponer casos y redactar pruebas pytest · DevAssist · 3 min"])
    P6["Revisar hallazgos y código de pruebas; aprobar o rechazar su ejecución · Persona revisora · 8 min ✋"]
    P7[["Si se aprueba, ejecutar las pruebas en una copia temporal del código de referencia · Herramienta ejecutar_pruebas · 1 min"]]
    P8(["Resumir resultados y señalar fuentes y limitaciones · DevAssist · 2 min"])
    P9["Validar la respuesta antes de trasladar comentarios a la merge request · Persona revisora · 5 min ✋"]
    P1 --> P2
    P2 --> P3
    P3 --> P4
    P4 --> P5
    P5 --> P6
    P6 --> P7
    P7 --> P8
    P8 --> P9
```

Avisos del TO-BE: `[]` (`avisos(to_be)`).

## 4. Comparación

| Antes (min) | Después (min) | Ahorro (min) | Ahorro (%) | Pasos de IA | Controles humanos |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 108 | 26 | 82 | 75.9 % | 3 | 2 |

## 5. Supuestos

1. Los 108 minutos del AS-IS desglosan una revisión pequeña: lectura (15), análisis (20), diseño y escritura de pruebas (35), ejecución e interpretación (20) y comunicación (5), más 3 minutos de preparación y 10 de consulta de normas. No se presentan como una medición del equipo.
2. Los 8 minutos del primer control cubren leer los hallazgos, comprobar que las pruebas representan el comportamiento esperado y decidir si se autoriza su ejecución. El código completo se muestra antes de pedir aprobación.
3. La ejecución propuesta usa `ejecutar_pruebas`, que trabaja sobre una copia temporal del código de referencia y requiere autorización explícita. La revisión final de 5 minutos sigue siendo humana; los borradores no se publican automáticamente en GitLab.
