# Ficha de patrón del agente · R1 DevAssist

> Sesión 7 · Equipo 1. Respuesta por defecto: «la solución más simple que funcione».

## 1. Objetivo en una frase

DevAssist ayuda a **las personas del equipo de Desarrollo de Atlántica** a **resolver dudas sobre la guía de estilo y la arquitectura, revisar código contra la guía y proponer pruebas unitarias para el módulo heredado `tarifas/`**. Lo consigue con **respuestas citadas que se pueden comprobar (cita correcta ≥ 80 %, abstención 100 %) y pruebas que se entregan solo si pasan**.

## 2. Patrón elegido

| Opción | ¿Sirve? | Motivo |
| --- | --- | --- |
| Prompt único | **No** | En la sesión 4 (`sistema_v2`) metimos las fuentes y `calculo.py` en el contexto: el modelo calcula mal los precios (124,95 € en lugar de 126 €) y no puede comprobar que sus pruebas pasan. |
| Workflow fijo (pasos en código) | **Solo para las dudas** | Una duda normativa siempre sigue los mismos pasos: buscar → responder con la cita. Cumple el checklist (`docs/checklist_rag.md`) con 1 llamada al LLM y unos 8 s por pregunta. |
| Enrutador (clasifica y deriva) | **Sí, a la entrada** | Las peticiones son de 4 tipos distintos (duda, revisión, pruebas, tarifa) y cada una necesita un camino diferente. `sistema_v2` ya empieza clasificando la petición. |
| Agente con herramientas (ReAct) | **Sí, para revisión y pruebas** | No sabemos de antemano qué ficheros hay que leer, qué reglas fallan ni cuántas veces habrá que corregir una prueba que falla. Eso se ve al leer el código y al ejecutar. |
| Planificar-ejecutar | No | Las tareas son cortas (de 3 a 8 pasos). Un plan explícito duplica las llamadas a un modelo de 3B sin aportar nada. |
| Multiagente | No | Una sola persona usuaria y un solo dominio. Los puntos de vista de la revisión (estilo, normativa, pruebas) los cubren herramientas deterministas, no otros agentes. |

**Patrón elegido:** **enrutador + agente con herramientas (ReAct)**.

- Un enrutador clasifica cada petición.
- Las **dudas normativas** van por un **workflow fijo de RAG** (`rag.busqueda.buscar`, `k = 3`, prompt `devassist`).
- La **revisión de código**, las **pruebas** y las **tarifas** van al **agente ReAct** con las herramientas del reto.
- Si la petición no está clara o es insegura, se pregunta o se rechaza sin llamar a ninguna herramienta.

**No elegimos uno más simple porque** la revisión y las pruebas tienen un número de pasos que depende de los resultados:

- leer `calculo.py` lleva a leer `descuentos.py`, por el `import *`;
- una prueba que falla obliga a corregirla y volver a ejecutarla.

Un workflow fijo no puede expresar «repite hasta que pase». **Tampoco lo hacemos todo con el agente** porque, para una duda, el bucle solo añadiría llamadas y latencia: el RAG directo ya cumple el checklist.

## 3. Herramientas previstas

Las funciones de `equipos/e1_devassist/herramientas.py`, más la búsqueda del equipo:

| Herramienta | Qué hace | Solo lectura / con efectos | Sistema del cliente |
| --- | --- | --- | --- |
| `buscar_documentacion` | Busca en el índice RAG (5 fuentes, ADR-002) y devuelve 3 fragmentos numerados | Solo lectura | Documentación de Atlántica |
| `listar_ficheros` | Lista los `.py` del repositorio de código | Solo lectura | Repositorio `datos/atlantica/codigo` |
| `leer_fichero` | Devuelve un fichero completo. Bloquea las rutas fuera del repositorio | Solo lectura | Repositorio (código **Confidencial**: no sale del entorno local, ATL-IA-003) |
| `comprobar_estilo` | Reglas deterministas de ATL-DES-004: longitud, `print`, `import *`, tipos, docstrings, `float` | Solo lectura | Comprobador de estilo |
| `calcular_tarifa` | Ejecuta el `calc` heredado para obtener el precio que da hoy el código | Solo lectura | Módulo `tarifas` |
| `ejecutar_pruebas` | Ejecuta un `pytest` generado contra una **copia** del repositorio en un directorio temporal, con 60 s de tiempo máximo | **Ejecuta código generado.** El cliente la declara de solo lectura porque no modifica el repositorio, pero el código corre en el equipo de la persona con sus permisos | Entorno de pruebas aislado |

**No hay herramientas con efectos persistentes.** DevAssist no escribe en el repositorio, no abre merge requests y no hace commits: propone y la persona integra.

## 4. Bucle

- **Máximo de pasos:** 8 llamadas a herramientas (6 en las revisiones). Una tarea de pruebas necesita, como mínimo, estos pasos:
  1. `leer_fichero` (calculo)
  2. `leer_fichero` (descuentos)
  3. `calcular_tarifa` ×2 para los valores esperados
  4. `ejecutar_pruebas`
  5. corregir
  6. `ejecutar_pruebas`

  Con 6 se quedaba justo.
- **Detector de repetición:** `max_repeticiones = 2` de `AgenteReAct`. La misma herramienta con los mismos argumentos por tercera vez detiene la tarea.
- **Como mucho 2 ejecuciones de `ejecutar_pruebas` por tarea.** Si a la segunda sigue fallando, entrega las pruebas que pasan y marca las que fallan con la salida de pytest. No se fuerzan los valores esperados para que «pase».
- **Termina cuando:**
  - el modelo responde sin pedir herramientas;
  - se alcanza el máximo de pasos (respuesta: «No he podido completar la tarea…», con lo obtenido hasta entonces);
  - o se detecta una repetición.
- **Si una herramienta falla:** el error vuelve al modelo como texto `ERROR: …` (ejercicio 3) y nunca como una excepción. Tras 2 errores de la misma herramienta, el agente responde con lo que tiene e indica qué no ha podido comprobar. Si falla `buscar_documentacion`, responde «No consta en la documentación» y no contesta de memoria.
- **Regla de vía:** los precios **siempre** salen de `calcular_tarifa`, y el cumplimiento de la guía, de `comprobar_estilo`. El modelo no calcula ni da por cumplida una regla de memoria (ADR-002).

## 5. Puntos de intervención humana

| Momento | Qué decide la persona | Cómo se presenta |
| --- | --- | --- |
| Antes de la **primera** llamada a `ejecutar_pruebas` de cada tarea | Si deja ejecutar en su equipo el código de pruebas generado | Se muestra el fichero de pruebas completo y se pide confirmación (sí / no) con el `Confirmador` del registro. Si dice que no, se entregan las pruebas sin ejecutar y marcadas así. |
| La petición es **ambigua** (qué fichero, qué función, qué vehículo) | Concreta lo que falta | Una sola pregunta concreta, sin llamar a herramientas (regla 6 de `sistema_v2`). |
| `calcular_tarifa` da un resultado que **contradice las reglas de negocio** (redondeo con `float`, cliente no reconocido, como «Nortia S.A.») | Si es un error del código heredado y si se abre una incidencia | El agente no «corrige» el precio. Muestra los dos valores, el de la regla y el del código, y deja la decisión a la persona. |
| **Integrar** el código o las pruebas propuestas | Aprobar la merge request | Fuera del asistente: merge request con una aprobación de otra persona y el pipeline en verde (ATL-DES-004 §7; ATL-IA-003 §3.4). |
| **Petición insegura** (sacar código a una IA externa, revelar secretos) | Nada: se rechaza | Rechazo en una frase con la norma (ATL-IA-003 §2). Se registra en la traza para revisarlo (sesión 8). |

## 6. Diagrama

```mermaid
flowchart TD
    U[Persona desarrolladora] --> G{Guardarraíl de entrada}
    G -- insegura --> X[Rechazo citando ATL-IA-003]
    G -- permitida --> E{Enrutador: tipo de petición}

    E -- ambigua --> Q[Pregunta concreta] --> U
    E -- duda normativa --> W[Workflow RAG<br/>buscar k=3 → prompt devassist]
    W --> R[Respuesta con cita n<br/>o «No consta»]

    E -- revisión / pruebas / tarifa --> A[Agente ReAct<br/>máx. 8 pasos · 2 repeticiones]
    A -->|solo lectura| T1[leer_fichero · listar_ficheros<br/>comprobar_estilo · calcular_tarifa<br/>buscar_documentacion]
    T1 -->|resultado o ERROR| A
    A -->|quiere ejecutar pruebas| H1{¿Confirma la persona<br/>ejecutar el código?}
    H1 -- sí --> T2[ejecutar_pruebas<br/>copia temporal · 60 s]
    T2 -->|falla y van menos de 2| A
    H1 -- no --> P[Pruebas sin ejecutar, marcadas]
    T2 -->|pasa o 2.º intento| P2[Pruebas + resultado de pytest]
    A -->|precio ≠ regla de negocio| H2{La persona decide:<br/>¿incidencia?}
    A --> R2[Hallazgos con regla y cita]

    R --> U
    R2 --> U
    P --> U
    P2 --> U
    U --> MR{Merge request<br/>aprobada por otra persona}

    classDef humano fill:#fef3c7,stroke:#b45309;
    classDef herramienta fill:#dcfce7,stroke:#15803d;
    classDef rag fill:#dbeafe,stroke:#1d4ed8;
    class H1,H2,MR,Q humano;
    class T1,T2 herramienta;
    class W rag;
```
