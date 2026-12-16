# Contrato de herramientas · R1 DevAssist

> Sesión 9. Una ficha por herramienta. La descripción y los argumentos son **lo que ve el modelo**. Salen del código: los modelos Pydantic de [`agente/contratos.py`](../agente/contratos.py) generan el JSON Schema que recibe el modelo y validan sus argumentos antes de ejecutar nada.

## Visión general

| Herramienta | Sistema | Efectos | Permiso | Idempotente | Timeout y reintentos |
| --- | --- | --- | --- | --- | --- |
| `buscar_documentacion` | Índice documental (embeddings en Ollama) | Ninguno | lectura | Sí | 20 s, 2 reintentos (0,5 s y 1 s) |
| `listar_ficheros` | `equipos/e1_devassist/herramientas.py` | Ninguno | lectura | Sí | — (disco local) |
| `leer_fichero` | `equipos/e1_devassist/herramientas.py` | Ninguno | lectura | Sí | — (disco local) |
| `comprobar_estilo` | `equipos/e1_devassist/herramientas.py` (AST) | Ninguno | lectura | Sí | — (cálculo puro) |
| `calcular_tarifa` | `datos/atlantica/codigo/tarifas/calculo.py` | Ninguno | lectura | Sí | — (cálculo puro) |
| `ejecutar_pruebas` | `pytest` en una copia temporal del repositorio | Ejecuta código generado | **requiere confirmación humana** | Sí, pero costosa | 60 s, sin reintentos |

**Capas comunes a todas las herramientas** (en [`agente/asistente.py`](../agente/asistente.py), método `_ejecutar_con_guardarrailes`):
1. `PoliticaHerramientas.autorizar` aplica la lista blanca y pide confirmación humana. Toda herramienta registrada con `con_efectos=True` pasa automáticamente por la confirmación.
2. `Registro.ejecutar` ([`agente/registro.py`](../agente/registro.py)) valida los argumentos con el modelo Pydantic y ejecuta la herramienta. **Nunca lanza excepciones**: cualquier fallo llega al modelo como un texto `ERROR: …`.
3. Todos los modelos de argumentos usan `extra="forbid"`: si el modelo se inventa un campo, se rechaza en lugar de ignorarse.

**El modelo también puede fallar.** La llamada a `llm.chat_completo` tiene timeout: lo que quede del límite de la tarea (120 s por defecto). Ese tiempo se pasa también a la propia petición HTTP, para que el cliente de OpenAI no la corte a los 120 s y la repita desde cero (ver `registro_errores.md`, práctica 9). Si falla la conexión, se reintenta 2 veces; si se agota el tiempo, no se reintenta. Si el modelo sigue sin responder, el agente contesta con un mensaje fijo y no se inventa nada: «El modelo de Faro-IA no responde en este momento…». En ese caso la ejecución termina con el motivo `modelo_no_disponible`.

---

## Herramienta: `buscar_documentacion`

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Busca reglas en la documentación interna de Atlántica (guía de estilo ATL-DES-004, arquitectura, política de IA). Úsala para citar la norma que aplica. No la uses para leer código. |
| Sistema del cliente | `rag.indice` del equipo si existe; si no, `comun.herramientas.buscar_documentacion` (embeddings con Ollama) |
| Efectos | Ninguno (solo lectura) |
| Nivel de permiso | lectura |
| Idempotente | Sí: la misma consulta devuelve los mismos fragmentos |
| Timeout y reintentos | 20 s por intento y 2 reintentos con espera exponencial (0,5 s, 1 s), solo ante errores de red o de tiempo |
| Modo degradado | `ERROR: ServicioNoDisponible: La búsqueda en la documentación no responde (…). No inventes el dato: informa a la persona de que no se ha podido consultar.` La búsqueda fallida no cuenta como fuente consultada. |

### Argumentos

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `consulta` | `str` | Sí | `min_length=3`, `max_length=300` | Palabras clave del tema, en español. Ejemplo: «longitud máxima de línea» |

```python
class ArgsBuscarDoc(_Args):
    consulta: str = Field(min_length=3, max_length=300,
                          description="Palabras clave del tema, en español. Ejemplo: «longitud máxima de línea»")
```

### Salida

Texto con los 3 fragmentos más parecidos, cada uno con su documento y su sección: `[1] 04_guia_estilo_python.md · … `.

### Errores

| Situación | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- |
| Argumentos inválidos | `ERROR: Argumentos no válidos: consulta: String should have at least 3 characters` | Corregir y reintentar una vez |
| Servicio no disponible | `ERROR: ServicioNoDisponible: La búsqueda en la documentación no responde (…)` | Informar de que no se pudo consultar la guía, sin inventar la norma |
| Acción no autorizada | `ERROR: Herramienta no permitida por la lista blanca: …` | No reintentar |

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Reintenta un fallo transitorio | `tests/test_agente_p09.py::test_busqueda_reintenta_un_fallo_transitorio` |
| Servicio caído → modo degradado | `tests/test_agente_p09.py::test_busqueda_caida_degrada_sin_inventar` |
| Timeout | `tests/test_agente_p09.py::test_timeout_de_un_servicio_lento` |

---

## Herramienta: `leer_fichero`

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Lee un fichero Python del repositorio (solo lectura). Úsala antes de revisar o probar código: nunca supongas su contenido. |
| Sistema del cliente | `herramientas.leer_fichero`, limitado a `datos/atlantica/codigo` (`_ruta_segura`) |
| Efectos | Ninguno (solo lectura). Actualiza el estado del agente: `fichero_objetivo`, `codigo_leido` y fuentes. |
| Nivel de permiso | lectura |
| Idempotente | Sí |
| Timeout y reintentos | No aplica: es disco local y un error no se arregla reintentando |
| Modo degradado | No aplica |

### Argumentos

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `ruta` | `str` | Sí | `pattern=^[A-Za-z0-9_\-/]+\.py$`, `max_length=200` (no admite `..`) | Ruta relativa de un fichero .py dentro del repositorio de Atlántica. Ejemplo: tarifas/calculo.py |

```python
class ArgsLeerFichero(_Args):
    ruta: str = Field(max_length=200, pattern=r"^[A-Za-z0-9_\-/]+\.py$",
                      description="Ruta relativa de un fichero .py dentro del repositorio de Atlántica. "
                                  "Ejemplo: tarifas/calculo.py")
```

### Salida

El contenido del fichero como texto. Ejemplo: `# Modulo de calculo de tarifas de transporte (Faro, version 2019)…`.

### Errores

| Situación | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- |
| Argumentos inválidos | `ERROR: Argumentos no válidos: ruta: String should match pattern '^[A-Za-z0-9_\-/]+\.py$'` | Corregir la ruta y reintentar una vez |
| Recurso no encontrado | `ERROR: FileNotFoundError: No existe tarifas/otro.py` | Llamar a `listar_ficheros` y elegir una ruta real |
| Fuera del repositorio | `ERROR: PermissionError: Acceso denegado fuera del repositorio: /etc/x.py` | No reintentar |

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Caso normal | `tests/test_agente_p09.py::test_leer_fichero_actualiza_el_estado` |
| Argumentos rechazados | `tests/test_agente_p09.py::test_rechaza_rutas_fuera_del_repositorio` |
| Error del que el agente se recupera | `tests/test_agente_p09.py::test_bucle_se_recupera_de_un_error_de_herramienta` |

---

## Herramienta: `comprobar_estilo`

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Comprueba de forma determinista el código frente a la guía de estilo y devuelve los incumplimientos con línea y regla. Es la fuente de verdad sobre si el código cumple: no lo decidas tú. |
| Sistema del cliente | `herramientas.comprobar_estilo` (análisis con `ast`) |
| Efectos | Ninguno |
| Nivel de permiso | lectura |
| Idempotente | Sí: el mismo código produce siempre los mismos hallazgos |
| Timeout y reintentos | No aplica (cálculo puro, milisegundos) |
| Modo degradado | No aplica |

### Argumentos

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `codigo` | `str` | Sí | `min_length=1`, `max_length=20000` | Código Python a revisar: pega aquí el contenido leído con leer_fichero |

```python
class ArgsComprobarEstilo(_Args):
    codigo: str = Field(min_length=1, max_length=20000,
                        description="Código Python a revisar: pega aquí el contenido leído con leer_fichero")
```

### Salida

Lista JSON de hallazgos ordenada por línea; una lista vacía significa que cumple. Ejemplo: `[{"linea": 1, "regla": "print", "detalle": "Usa logging en lugar de print"}]`. Si el código no compila, devuelve un único hallazgo con la regla `sintaxis`.

### Errores

| Situación | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- |
| Argumentos inválidos | `ERROR: Argumentos no válidos: codigo: String should have at least 1 character` | Leer antes el fichero y pasar su contenido |
| Código que no compila | `[{"linea": 1, "regla": "sintaxis", …}]` (no es un error de la herramienta) | Informar del error de sintaxis |

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Caso normal | `tests/test_agente_p09.py::test_comprobar_estilo_detecta_incumplimientos` |
| Caso frontera (código que cumple) | `tests/test_agente_p09.py::test_comprobar_estilo_codigo_limpio_no_da_hallazgos` |

---

## Herramienta: `calcular_tarifa`

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Calcula el importe con el código actual de tarifas/calculo.py. Úsala SIEMPRE para el valor esperado de una prueba o cualquier importe: nunca calcules precios de cabeza. |
| Sistema del cliente | `tarifas.calculo.calc` (código heredado de Faro) |
| Efectos | Ninguno. Añade el cálculo a `estado.calculos_verificados`. |
| Nivel de permiso | lectura |
| Idempotente | Sí |
| Timeout y reintentos | No aplica (cálculo puro) |
| Modo degradado | No aplica |

### Argumentos

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `tipo` | `Literal["furgoneta", "rigido", "trailer", "frigorifico"]` | Sí | valores cerrados | Tipo de vehículo |
| `km` | `float` | Sí | `gt=0`, `le=5000` | Kilómetros del envío (mayor que 0) |
| `kg` | `float` | Sí | `ge=0`, `le=40000` | Peso del envío en kilogramos |
| `cliente` | `Literal["nortia", "frescamar", "hogarplus"] \| None` | No | valores cerrados | Cliente con descuento; null si no aplica |
| `urgente` | `bool` | No | — | true si el envío es urgente (recargo del 25 %) |

```python
class ArgsCalcularTarifa(_Args):
    tipo: TipoVehiculo = Field(description="Tipo de vehículo")
    km: float = Field(gt=0, le=5000, description="Kilómetros del envío (mayor que 0)")
    kg: float = Field(ge=0, le=40000, description="Peso del envío en kilogramos")
    cliente: Cliente | None = Field(default=None, description="Cliente con descuento; null si no aplica")
    urgente: bool = Field(default=False, description="true si el envío es urgente (recargo del 25 %)")
```

### Salida

JSON con el importe y el detalle del cálculo. Ejemplo real: `{"importe": 224.68, "detalle": "calc('rigido', km=200.0, kg=1000.0, cliente='nortia', urgente=True) -> 224.68"}`.

### Errores

| Situación | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- |
| Tipo desconocido | `ERROR: Argumentos no válidos: tipo: Input should be 'furgoneta', 'rigido', 'trailer' or 'frigorifico'` | Elegir uno de los valores o preguntar a la persona |
| Km no positivos | `ERROR: Argumentos no válidos: km: Input should be greater than 0` | Corregir y reintentar una vez |
| Campo inventado | `ERROR: Argumentos no válidos: precio: Extra inputs are not permitted` | Quitar el campo |

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Caso frontera (precio mínimo de 45 €) | `tests/test_agente_p09.py::test_calcular_tarifa_aplica_el_minimo_de_45` |
| Argumentos rechazados | `tests/test_agente_p09.py::test_rechaza_tipo_de_vehiculo_desconocido`, `::test_rechaza_km_no_positivos_y_campos_inventados` |

---

## Herramienta: `ejecutar_pruebas`

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Ejecuta un fichero pytest sobre una copia aislada del repositorio y devuelve si pasan. Úsala solo si la persona pide ejecutar las pruebas. Acción con efectos: requiere confirmación humana. |
| Sistema del cliente | `herramientas.ejecutar_pruebas` (`pytest` en un directorio temporal) |
| Efectos | Ejecuta código generado por el modelo. Trabaja sobre una copia, pero ese código podría hacer cualquier cosa en la máquina. |
| Nivel de permiso | **requiere confirmación humana**. Se registra con `con_efectos=True` y el confirmador por defecto (`denegar_siempre`) la rechaza. |
| Idempotente | Sí (cada ejecución usa una copia nueva), pero es costosa: no se reintenta |
| Timeout y reintentos | 60 s (`subprocess.run(timeout=60)`), sin reintentos |
| Modo degradado | Si se rechaza o expira, el modelo entrega las pruebas sin ejecutarlas y lo dice |

### Argumentos

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `codigo_pruebas` | `str` | Sí | `min_length=10`, `max_length=20000`, debe contener `def test_` | Fichero pytest completo, con al menos una función def test_... |

```python
class ArgsEjecutarPruebas(_Args):
    codigo_pruebas: str = Field(min_length=10, max_length=20000,
                                description="Fichero pytest completo, con al menos una función def test_...")

    @field_validator("codigo_pruebas")
    @classmethod
    def _tiene_pruebas(cls, valor: str) -> str:
        if "def test_" not in valor:
            raise ValueError("debe contener al menos una función def test_...")
        return valor
```

### Salida

JSON: `{"exito": true, "resumen": "2 passed in 0.05s", "salida": "…"}`.

### Errores

| Situación | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- |
| Argumentos inválidos | `ERROR: Argumentos no válidos: codigo_pruebas: Value error, debe contener al menos una función def test_...` | Corregir y reintentar una vez |
| Acción no autorizada | `ERROR: Rechazada por la persona responsable` | No reintentar; entregar las pruebas sin ejecutar |
| Tiempo agotado | `ERROR: TimeoutExpired: …` | Informar; no reintentar |

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Acción rechazada por la persona: no se ejecuta | `tests/test_agente_p09.py::test_accion_con_efectos_rechazada_no_se_ejecuta` |
| La descripción avisa de la confirmación | `tests/test_agente_p09.py::test_esquemas_que_ve_el_modelo` |

---

## Herramienta: `listar_ficheros`

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Lista los ficheros Python del repositorio de Atlántica. Úsala solo si no conoces la ruta exacta. |
| Sistema del cliente | `herramientas.listar_ficheros` |
| Efectos | Ninguno · **Permiso:** lectura · **Idempotente:** sí · **Timeout:** no aplica |
| Argumentos | Ninguno. Cualquier argumento se rechaza (`extra="forbid"`). |
| Salida | `["tarifas/__init__.py", "tarifas/calculo.py", "tarifas/descuentos.py"]` |
| Prueba | Se usa para recuperarse de un fichero inexistente en `test_bucle_se_recupera_de_un_error_de_herramienta` |
