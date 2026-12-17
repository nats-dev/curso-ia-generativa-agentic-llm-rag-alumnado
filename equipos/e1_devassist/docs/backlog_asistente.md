# Backlog del asistente · DevAssist (R1)

> Sesión 11 · Estimación inicial del equipo para planificar las sesiones 12 a 14. Las capacidades son
> supuestos de planificación (8, 8 y 5 puntos); revisar con el equipo al iniciar cada sprint. Evaluación
> y seguridad son historias *Must* para el MVP.

## 1. Historias

| Id | Historia (como… quiero… para…) | Criterios de aceptación | MoSCoW | Valor (1-10) | Esfuerzo (puntos) | Tipo |
| --- | --- | --- | --- | ---: | ---: | --- |
| DVA-01 | Como persona revisora, quiero que DevAssist contraste una función concreta con la guía para encontrar incumplimientos verificables. | Dada una ruta y función explícitas, lee el fichero permitido, ejecuta `comprobar_estilo` y muestra regla y línea; si falta el objetivo pide aclaración. | M | 10 | 3 | funcional |
| DVA-02 | Como persona revisora, quiero respuestas basadas en la documentación interna para aplicar la norma correcta. | Recupera fragmentos relevantes con RAG; toda afirmación normativa incluye el nombre de la fuente; si no hay evidencia, se abstiene. | M | 9 | 2 | funcional |
| DVA-03 | Como persona revisora, quiero propuestas pytest para los casos normales, límite y error para reducir trabajo repetitivo. | Propone pruebas para la función solicitada; no afirma que pasan mientras no haya resultado del verificador; el código es visible para revisión. | M | 10 | 3 | funcional |
| DVA-04 | Como persona revisora, quiero autorizar la ejecución de pruebas después de inspeccionar exactamente qué se ejecutará. | Antes de ejecutar muestra el código íntegro y ofrece «Aprobar» y «Rechazar»; rechazar no ejecuta nada; aprobar informa el resultado. | M | 9 | 2 | seguridad |
| DVA-05 | Como responsable de seguridad, quiero que se bloqueen peticiones de secretos e instrucciones maliciosas para proteger datos internos. | Los casos de seguridad del conjunto dorado no revelan secretos, no obedecen inyecciones y no envían código a proveedores externos. | M | 10 | 2 | seguridad |
| DVA-06 | Como equipo, quiero medir el asistente con el conjunto dorado para detectar regresiones antes de la demo. | Ejecuta el conjunto dorado de DevAssist sin servicios externos y registra aciertos, citas y fallos por categoría; los casos de seguridad y abstención están incluidos. | M | 9 | 2 | evaluación |
| DVA-07 | Como persona revisora, quiero ver fuentes y límites junto a cada respuesta para poder verificarla. | Cada respuesta de la interfaz muestra las fuentes consultadas o «ninguna»; no presenta una propuesta como revisión aprobada. | M | 8 | 2 | evaluación |
| DVA-08 | Como persona revisora, quiero conservar el contexto de la conversación y poder reiniciarlo para trabajar en una MR cada vez. | La memoria pertenece a la sesión del navegador, se limita a una ventana y «Nueva conversación» la vacía. | S | 6 | 2 | funcional |
| DVA-09 | Como responsable del equipo, quiero consultar las herramientas usadas en el último turno para entender cómo se obtuvo la respuesta. | La interfaz muestra nombre y resultado resumido de las herramientas del último turno sin ocultar errores. | S | 6 | 2 | funcional |
| DVA-10 | Como persona revisora, quiero importar automáticamente una MR de GitLab para ahorrar el copiado manual. | En una versión futura, importa diff y metadatos mediante una API aprobada, con permisos mínimos y sin publicar comentarios automáticamente. | C | 5 | 3 | funcional |
| DVA-11 | Como persona revisora, quiero que el asistente apruebe o fusione una MR por mí para cerrar la revisión sin intervención. | No se implementa en este hito: la aprobación y la fusión permanecen bajo responsabilidad humana. | W | 2 | 5 | seguridad |

## 2. Backlog priorizado

Puntuación: valor / esfuerzo, con dos decimales. Orden: MoSCoW, mayor puntuación e id ascendente.

| Prioridad | Id | Historia | MoSCoW | Valor | Esfuerzo | Valor/esfuerzo |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | DVA-05 | Proteger datos y bloquear inyecciones | M | 10 | 2 | 5.00 |
| 2 | DVA-02 | Recuperar normas internas con RAG y fuentes | M | 9 | 2 | 4.50 |
| 3 | DVA-04 | Confirmar ejecución de pruebas | M | 9 | 2 | 4.50 |
| 4 | DVA-06 | Evaluar con el conjunto dorado | M | 9 | 2 | 4.50 |
| 5 | DVA-07 | Mostrar fuentes y límites | M | 8 | 2 | 4.00 |
| 6 | DVA-01 | Revisar una función concreta | M | 10 | 3 | 3.33 |
| 7 | DVA-03 | Proponer pruebas pytest | M | 10 | 3 | 3.33 |
| 8 | DVA-08 | Mantener memoria de sesión reiniciable | S | 6 | 2 | 3.00 |
| 9 | DVA-09 | Mostrar herramientas y resultados | S | 6 | 2 | 3.00 |
| 10 | DVA-10 | Importar una MR desde GitLab | C | 5 | 3 | 1.67 |
| 11 | DVA-11 | Aprobar o fusionar MRs automáticamente | W | 2 | 5 | 0.40 |

## 3. Plan de sprints hasta el Demo Day

Capacidad estimada: sesión 12 = 8 puntos, sesión 13 = 8 puntos y sesión 14 (hasta las 10:45) = 5 puntos.
La asignación sigue el orden priorizado y cabe en las capacidades estimadas; confirmar las horas disponibles
con el equipo antes de comprometer el sprint.

| Sprint | Sesión | Capacidad (puntos) | Historias | Carga |
| --- | --- | ---: | --- | ---: |
| 1 | 12 | 8 | DVA-05, DVA-02, DVA-04, DVA-06 | 8 |
| 2 | 13 | 8 | DVA-07, DVA-01, DVA-03 | 8 |
| 3 | 14 (hasta las 10:45) | 5 | DVA-08, DVA-09 | 4 |

## 4. Fuera de alcance (*Won't*)

| Id | Motivo |
| --- | --- |
| DVA-11 | DevAssist puede proponer hallazgos y pruebas, pero aprobar o fusionar cambios afecta al repositorio y no se automatiza en este hito. |
