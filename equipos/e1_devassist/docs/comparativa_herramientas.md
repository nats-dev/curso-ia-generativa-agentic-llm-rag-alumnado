# DevAssist: comparativa de herramientas y modelos

## Comparativa de motores

La política de Atlántica aprueba Faro-IA para información Interna y Confidencial.
Que un motor se ejecute en local no lo convierte automáticamente en una
herramienta aprobada: el código fuente del reto es Confidencial. Las opciones
locales solo deben procesarlo si se despliegan dentro de Faro-IA o reciben
aprobación expresa del Comité de IA y de Seguridad.

| Criterio | Ollama | LM Studio | Colibri | Servicio en la nube |
| --- | --- | --- | --- | --- |
| Privacidad de los datos de Atlántica | Inferencia local; el texto no se envía al proveedor del motor. El equipo y la configuración deben estar aprobados y protegidos. | Inferencia local; misma condición de aprobación y protección del equipo. | Inferencia local según el laboratorio del curso; la lectura de pesos desde disco no equivale por sí sola a aprobación. | Los datos salen de Atlántica. Solo información Pública, salvo aprobación expresa y contrato; comprobar alojamiento en el EEE. |
| Facilidad de instalación y uso | CLI sencilla, descarga y ejecución de modelos; requiere gestionar modelos y recursos locales. | Interfaz gráfica sencilla para descargar y explorar; hay que cargar un modelo e iniciar su servidor para la API. | Configuración más especializada; los modelos MoE grandes son muy lentos al leer expertos desde disco. | Inicio rápido con cuenta y API; no hay que operar hardware de inferencia, pero sí gestionar claves, límites y proveedor. |
| Integración desde Python (API) | API compatible con OpenAI; utilizable desde `comun.llm` cambiando la URL base. | Servidor local compatible con OpenAI; utilizable desde `comun.llm` con su URL y el modelo cargado. | El curso lo contempla como motor compatible con el cliente común; verificar el endpoint y el formato de herramientas del despliegue. | API del proveedor; el cliente debe adaptarse a su formato y contrato. No llamar directamente desde DevAssist: la arquitectura exige Faro-IA. |
| Velocidad medida (tokens/s) en el portátil | `granite4:micro`: 24.9 tokens/s de media; 3.1 s por respuesta. | `granite-4.0-micro`: 27.2 tokens/s de media; 3.4 s por respuesta. | No aplica: no se midió en este portátil. | No aplica: el cómputo no se ejecuta en este portátil. |
| Licencia y coste | El motor no cobra por token; hay coste de equipo y electricidad. La licencia de los pesos depende del modelo y debe revisarse por separado. | La aplicación se usa sin coste en este laboratorio; revisar sus condiciones corporativas y la licencia individual de los pesos antes de producción. | Coste de hardware, almacenamiento y operación local; licencia del motor/modelo a verificar con el responsable del laboratorio. | Coste variable por uso y condiciones del proveedor; requiere revisar contrato, tratamiento de datos y licencia de salida. |
| Encaje con la política de Atlántica | No aprobado por defecto para código Confidencial; viable solo como parte de Faro-IA o con aprobación expresa. | No aprobado por defecto para código Confidencial; viable solo como parte de Faro-IA o con aprobación expresa. | No aprobado por defecto para código Confidencial; requiere la misma aprobación y controles que cualquier motor local. | No usar con código Confidencial sin aprobación expresa y contrato. La política exige alojamiento en el EEE y la arquitectura exige pasar por Faro-IA. |
| ¿Lo recomendaríamos para DevAssist? ¿Para qué? | Sí, para prototipos locales con datos sintéticos y evaluación aprobada; para producción, solo detrás de Faro-IA. | Sí, para exploración visual y comparar modelos con datos sintéticos; no como acceso directo a código real sin aprobación. | No como motor por defecto: la lentitud de modelos grandes perjudica la revisión interactiva. Puede servir para demostraciones de inferencia. | No directamente para revisar el código de Atlántica. Considerarlo solo con aprobación, contrato y acceso mediante Faro-IA. |

## Comparativa de modelos

### Diseño de la prueba

Se usaron cinco preguntas propias de DevAssist, con temperatura 0 y el mismo
contexto para los tres modelos. El mensaje de sistema pidió responder en
español, en 120 palabras como máximo y sin inventar requisitos. Se limitó cada
respuesta a 800 tokens y se hizo una llamada de calentamiento por modelo, que
se excluye. El tiempo medio y los tokens/s se calculan sobre las cinco
respuestas; tokens/s es la media de tokens de generación divididos por el
tiempo de cada llamada. Puede incluir tokens internos de razonamiento, no solo
texto visible. La prueba se ejecutó el 4/12/2026 en Windows, con Intel Core
i7-10750H, 16 GB de RAM y NVIDIA GeForce RTX 2070; la configuración de
aceleración queda a cargo del motor.

Rúbrica definida antes de puntuar:

- **1:** respuesta incorrecta o no utilizable.
- **2:** errores importantes o incumple el formato solicitado.
- **3:** parcialmente correcta, pero omite un requisito clave o incluye
  afirmaciones no fundamentadas.
- **4:** correcta y utilizable, con alguna omisión menor.
- **5:** correcta, completa, concreta y fiel al contexto dado.

Preguntas evaluadas:

1. «Contexto ATL-DES-004: Python 3.12; Black con máximo 100 caracteres por
   línea; los importes se representan con `decimal.Decimal`, nunca `float`;
   redondeo a 2 decimales con `ROUND_HALF_UP` solo al final. ¿Qué regla sobre
   líneas, tipo monetario y redondeo debo seguir?»
2. «Contexto ATL-DES-004: imports explícitos (no `import *`); funciones
   públicas con anotaciones de tipo y docstring en español; prohibido `print`
   en producción; no comparar con `== True/False/None`. Revisa estos
   fragmentos: `from tarifas.descuentos import *`; `def calc(tipo, km, kg,
   cliente=None, urgente=False):`; `print('error')`; `if urgente == True:`.»
3. «Contexto de `calc`: furgoneta cuesta 0.62 por km; si kg>1000 se suma
   `(kg-1000)*0.02*km/100`; mínimo 45; luego recargo combustible 7.5%; `round`
   final a 2 decimales; km<=0 devuelve None. Escribe tres aserciones pytest
   para 100 km con kg=1000, 100 km con kg=1001 y km=0. Calcula los dos
   precios.»
4. «La función real es `calc_iva(precio): return round(precio * 1.21, 2)`.
   Escribe solo dos pruebas pytest, una para 100 y otra para 10.01, con
   resultados esperados exactos.»
5. «Contexto ATL-ARQ-005: los servicios con LLM llaman solo a través de la
   pasarela Faro-IA; las aplicaciones RAG usan PostgreSQL con pgvector e
   indican siempre la fuente de cada respuesta. Resume estas dos obligaciones
   en dos viñetas.»

### Resultados

| Modelo | Tiempo medio (s) | Tokens/s medio | Calidad media (1-5) | ¿Admite herramientas? |
| --- | ---: | ---: | ---: | --- |
| `granite4:micro` | 3.1 | 24.9 | 3.8 | Sí; llamada estructurada verificada |
| `gemma3:4b` | 4.0 | 31.4 | 3.8 | No; Ollama rechaza herramientas para este modelo |
| `qwen3:4b` | 11.3 | 59.6 | 3.4 | Sí; llamada estructurada verificada |

| Pregunta | `granite4:micro` | `gemma3:4b` | `qwen3:4b` |
| --- | ---: | ---: | ---: |
| 1. Estilo y dinero | 5 | 5 | 5 |
| 2. Revisión de código | 5 | 5 | 5 |
| 3. Pruebas de `calc` | 1 | 1 | 1 |
| 4. Pruebas de `calc_iva` | 3 | 3 | 1 |
| 5. Faro-IA y fuentes RAG | 5 | 5 | 5 |

La capacidad de herramientas se comprueba solicitando a cada modelo que llame
a una función inocua de consulta de guía; se cuenta como compatible solo si la
API devuelve una llamada estructurada a esa función, no por una afirmación del
modelo. Granite también generó una llamada estructurada desde LM Studio.

**Observación sobre Qwen:** en la prueba común, las preguntas 3 y 4 agotaron
el límite de 800 tokens sin producir respuesta visible. En una repetición con
un límite de 1600 tokens, la pregunta 3 dio los importes correctos (66.65 y
66.67), pero usó el nombre de función `calculate` en vez de `calc`; tardó 16.0
segundos. La pregunta 4 volvió a agotar el límite tras 106.7 segundos sin
respuesta visible. La puntuación y la media de la tabla corresponden a la
prueba común de 800 tokens.

### Recomendación

Para producción, la elección debe ser un modelo disponible a través de
Faro-IA, con acceso solo a lectura, ejecución de pruebas aislada y revisión
humana obligatoria. Como motor por defecto para DevAssist recomendamos
`granite4:micro`: empató la mejor calidad media en la prueba común (3.8/5),
respondió en unos 3.1 segundos y sí llamó a la herramienta de prueba. No debe
calcular tarifas ni aprobar pruebas por sí solo: falló la pregunta de límites
de `calc`, así que esos valores deben verificarse con código determinista y
las pruebas generadas deben ejecutarse y revisarse. Gemma empató en calidad,
pero no es adecuado como modelo de agente porque no admite llamadas a
herramientas; Qwen sí las admite, pero fue más lento y no terminó dos respuestas
con el límite común.

## Fuentes

- [Política de uso responsable de IA](../../../datos/atlantica/documentos/03_politica_uso_ia.md)
- [Política de seguridad de la información](../../../datos/atlantica/documentos/02_politica_seguridad_informacion.md)
- [Arquitectura de referencia ATL-ARQ-005](../../../datos/atlantica/documentos/05_arquitectura_referencia.md)
- [Apuntes de la sesión 2](../../../sesion_02_ia_responsable_genai/README.md)
