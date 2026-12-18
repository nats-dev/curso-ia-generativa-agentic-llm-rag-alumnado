# Informe de validación y trazabilidad · R1 DevAssist

> Sesión 12. Validación en tres capas de los documentos que genera el pipeline de `documental/`: comprobaciones deterministas, juez LLM con rúbrica y revisión humana.

## 1. Configuración

| Elemento | Valor |
| --- | --- |
| Documento generado | Informe de revisión de un fichero de código: incumplimientos de la guía (`comprobar_estilo`), pruebas de caracterización con su resultado (`ejecutar_pruebas`) y propuesta de refactorización explicada |
| Normativa que fija su estructura | `04_guia_estilo_python.md` (ATL-DES-004 v3.2): la sección 2 del informe recorre las §1-§7 de la guía y cada incumplimiento cita su sección |
| Modelo de redacción y huella del prompt | `granite4:micro`, temperatura 0, salida estructurada (`Redaccion`) · prompt `610d2db574d9` |
| Modelo del juez y huella de la rúbrica | `granite4:micro` (juez de la validación) y `qwen3:4b` con ventana de 8192 tokens (calibración comparada), temperatura 0, salida estructurada (`JuicioRevision`) · rúbrica `2563d51428ab` |
| Entradas (5) | `tarifas/calculo.py`, `tarifas/descuentos.py` (código heredado) y `documental/entradas/precio_iva.py` (limpio), `rutas.py` (intermedio), `informe_envios.py` (muchos fallos) |
| Salidas | `salidas/revision_<fichero>.md` + `.json` (datos, redacción, modelo, huellas, tokens), `salidas/validacion_<fichero>.md`, `salidas/validacion_resumen.json`, `salidas/inyeccion_errores.json`, `salidas/calibracion_<modelo>.json` |

Reproducir, desde la raíz del curso:

```bash
python -m equipos.e1_devassist.documental.validacion --generar      # genera y valida las 5 entradas
python -m equipos.e1_devassist.documental.validacion --inyectar     # errores inyectados
python -m equipos.e1_devassist.documental.calibrar_juez             # calibración del juez (granite4:micro)
LLM_TIMEOUT=3600 python -m equipos.e1_devassist.documental.calibrar_juez --modelo qwen3:4b --num-ctx 8192
```

## 2. Comprobaciones deterministas (4 o más)

Ocho comprobaciones (`documental/validacion.py`). Vuelven a leer el fichero revisado y la guía: no se fían de lo que dice el informe.

| Comprobación | Qué verifica | Doc 1 calculo | Doc 2 descuentos | Doc 3 precio_iva | Doc 4 rutas | Doc 5 informe_envios |
| --- | --- | --- | --- | --- | --- | --- |
| `estructura` | Las 6 secciones de la plantilla, en orden y sin secciones de más | ✅ | ✅ | ✅ | ✅ | ✅ |
| `incumplimientos_completos` | La tabla de la sección 3 tiene exactamente los pares (línea, regla) que devuelven hoy `comprobar_estilo` + `comprobar_nombres`; la suma de la sección 2 y la cabecera coinciden | ✅ 22 | ✅ 7 | ✅ 0 | ✅ 6 | ✅ 15 |
| `trazabilidad_lineas` | Cada fila cita `L<n>` y la línea n del fichero contiene la evidencia citada y lo que dice la regla (`print(`, `def <función>`, el literal float, `import *`...) | ✅ 22/22 | ✅ 7/7 | ✅ (sin filas) | ✅ 6/6 | ✅ 15/15 |
| `secciones_guia` | Toda «§N» citada existe en la guía y los títulos de la sección 2 son los de la guía | ✅ | ✅ | ✅ | ✅ | ✅ |
| `pruebas_reproducibles` | Nº de pruebas en la tabla = nº de `def test_` en el código = «N passed», y al volver a ejecutarlas con `ejecutar_pruebas` dan el mismo resultado | ✅ 6 | ✅ 4 | ✅ 4 | ✅ 5 | ✅ 4 |
| `cifras_redaccion` | Toda cifra de los párrafos del modelo está en los datos que recibió | ✅ | ✅ | ✅ | ✅ | ✅ (❌ en la 1.ª versión: falso positivo, ver §5) |
| `lineas_redaccion` | Toda «línea N» que cita el modelo es una línea con incumplimiento | ✅ (0 citas) | ✅ (0 citas) | ✅ (0 citas) | ✅ (0 citas) | ✅ (0 citas) |
| `huellas` | El informe declara el modelo y su huella de prompt es la actual, y la huella del fichero coincide con la del fichero de hoy (informe no caducado) | ✅ | ✅ | ✅ | ✅ | ✅ |

Además, `generar.comprobar_ventana` comprueba en cada llamada al modelo (redactor y juez) que este ha leído la entrada entera (ver §5, primera fila). No ha saltado en ninguna de las llamadas finales.

**Errores inyectados a propósito** en el documento 1 (`--inyectar`, `salidas/inyeccion_errores.json`; juez `granite4:micro` con la entrada corregida):

| Error inyectado | Comprobaciones que fallan | Juez granite4:micro |
| --- | --- | --- |
| Borrar la sección 4 (tabla, resultado y párrafo de pruebas) | `estructura`, `pruebas_reproducibles` | 10/10, cumple |
| Cambiar la línea de un hallazgo (12 → 13) | `incumplimientos_completos`, `trazabilidad_lineas` | 10/10, cumple (no ve las tablas) |
| Borrar una fila de incumplimientos | `incumplimientos_completos` | 10/10, cumple (no ve las tablas) |
| Añadir al resumen un precio inventado (151.20 €) | `cifras_redaccion` | 10/10, cumple |
| Añadir «Las pruebas fallan» (pasan las 6) | ninguna | 9/10, cumple |
| Añadir una regla inventada («variables globales mutables, §5») | ninguna | 10/10, cumple |

Las comprobaciones detectan los 4 errores que afectan a estructura, datos o cifras. Los 2 errores semánticos solo los puede detectar un juez o una persona.

## 3. Rúbrica del juez

El juez recibe los **datos de origen** (JSON compacto, con los incumplimientos agrupados por regla) y **solo los cuatro párrafos del modelo**. No recibe las tablas, que validan las comprobaciones deterministas, y así la entrada cabe en la ventana del modelo (ver §5). Puntúa de 0 a 2 cada criterio. La nota total y el «cumple» los calcula el código: **cumple = fidelidad 2 y total ≥ 7/10**.

| Criterio | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Fidelidad | Afirma algo falso o inventado (líneas, reglas, cifras, resultados) | Imprecisión menor que no cambia la conclusión (generaliza, nombra mal una regla) | Todo lo que afirma está en los datos |
| Cobertura | Faltan dos o más reglas incumplidas | Falta una | Menciona todas (o dice que no hay ninguna) |
| Pruebas | Contradice el resultado | Explica qué fijan **o** si pasan, no ambas | Explica qué comportamiento fijan y si pasan o fallan |
| Refactorización | Propone cambios que no están en los datos o que contradicen la guía | Cambios correctos, pero en otro orden o sin exigir antes las pruebas en verde | Mismo orden que la tabla y exige las pruebas en verde antes |
| Claridad | Confuso | Comprensible pero repetitivo, vago o con jerga interna | Claro, técnico y útil para quien revisa la merge request |

## 4. Calibración: juez frente a personas

La nota del equipo se pone con la misma rúbrica, leyendo solo los párrafos de redacción de cada `salidas/revision_*.md` (las notas están también en `documental/calibrar_juez.py`, `NOTAS_EQUIPO`). Orden de los criterios: fidelidad · cobertura · pruebas · refactorización · claridad. Diferencia = juez − equipo.

| Documento | Nota del juez (granite4:micro) | Nota del equipo | Diferencia | En qué discrepan |
| --- | --- | --- | --- | --- |
| 1 calculo | 10 (2·2·2·2·2) · cumple | 7 (1·2·1·1·2) · **no cumple** | +3 | Llama «problemas de versionado» a los de §1 (el formato y ruff). No dice si las pruebas pasan. Pone `print` después de los tipos, al revés que la tabla, y no exige las pruebas en verde antes |
| 2 descuentos | 10 · cumple | 6 (1·1·1·1·2) · **no cumple** | +4 | Dice que las pruebas confirman que «el comportamiento actual es correcto», cuando la caracterización solo fija lo que hace hoy el código, incluido el `except:` que oculta el error con `None`. No explica el `except` genérico. Atribuye `nombre_corto` a «la función» cuando el problema es el parámetro `c` |
| 3 precio_iva | 10 · cumple | 8 (2·2·1·2·1) · cumple | +2 | No explica qué fijan las pruebas. Copia nombres internos del JSON («`total_incumplimientos` es 0») |
| 4 rutas | 10 · cumple | 9 (2·2·2·1·2) · cumple | +1 | Fiel a los datos, pero no exige las pruebas en verde antes de refactorizar. Además arrastra un falso positivo de la herramienta (ver §5) que la rúbrica no penaliza |
| 5 informe_envios | 10 · cumple | 4 (0·1·1·1·1) · **no cumple** | +6 | Dice que los importes van «sin redondeo adecuado» (falso: hay `round(total, 2)`). Etiqueta el cambio del `import *` como `float_importe`. La explicación de incumplimientos omite el `except` genérico y las comparaciones. Dice que las funciones «funcionen correctamente» |

**Resumen de la calibración** (`salidas/calibracion_<modelo>.json`). Un juez se da por calibrado si coincide con el equipo en el «cumple» en al menos 4 de 5 documentos y detecta al menos 3 de los 4 errores inyectados en la redacción: párrafo de pruebas borrado, cifra inventada, «las pruebas fallan» y regla inventada.

| Juez | Acuerdo en «cumple» | Diferencia media | Errores de redacción detectados | Tiempo por juicio | ¿Calibrado? |
| --- | --- | --- | --- | --- | --- |
| `granite4:micro` (versión inicial, entrada recortada) | 2/5 | +3,2 | 0/4 | ~2 min | No |
| `granite4:micro` (entrada corregida) | 2/5 | +3,2 | 1/4 (solo «las pruebas fallan», y aun así 9/10 y cumple) | 4-25 s | **No** |
| `qwen3:4b`, ventana 8192 | 2/5 | +2,4 | 3/4 (párrafo de pruebas borrado, «las pruebas fallan» y regla inventada; solo la regla inventada le hace dar «no cumple») | 52 s de media (18-70 s), con GPU (RTX 2070, 100 % GPU en `ollama ps`) | **No** |

Notas de `qwen3:4b` (`salidas/calibracion_qwen3_4b.json`), con el mismo orden de criterios:

| Documento | Nota del juez (qwen3:4b) | Nota del equipo | Diferencia | En qué discrepan |
| --- | --- | --- | --- | --- |
| 1 calculo | 9 (2·2·2·1·2) · cumple | 7 (1·2·1·1·2) · **no cumple** | +2 | Coincide en refactorización 1: ve que el orden de `print` y de los tipos no es el de la tabla. No penaliza «problemas de versionado» (fidelidad 2) ni que no diga si las pruebas pasan (pruebas 2) |
| 2 descuentos | 9 (2·1·2·2·2) · cumple | 6 (1·1·1·1·2) · **no cumple** | +3 | Coincide en cobertura 1: falta el `except_generico` (L14). No marca que el «comportamiento actual es correcto» ni lo de `nombre_corto` (fidelidad 2), ni que la refactorización no exija las pruebas en verde |
| 3 precio_iva | 10 (2·2·2·2·2) · cumple | 8 (2·2·1·2·1) · cumple | +2 | Sin motivos. No ve que falte qué fijan las pruebas ni los nombres internos del JSON |
| 4 rutas | 9 (2·2·2·1·2) · cumple | 9 (2·2·2·1·2) · cumple | 0 | Ninguna: mismas notas y mismo motivo (no exige las pruebas en verde antes de refactorizar) |
| 5 informe_envios | 9 (2·2·1·2·2) · cumple | 4 (0·1·1·1·1) · **no cumple** | +5 | No ve «sin redondeo adecuado», la etiqueta `float_importe` del `import *` ni el «funcionen correctamente» (fidelidad 2), ni el `except` y las comparaciones que faltan (cobertura 2). Su pruebas 1 coincide con el equipo, pero por un motivo falso: dice que la prueba 2 no es de `ticket_medio`, y es `test_02_ticket_medio_lista_vacia_el_except_generico` |

Errores inyectados en la redacción del documento 1 (original: 9, refactorización 1, pruebas 2, fidelidad 2):

| Error inyectado | Criterio que debe bajar | Nota de qwen3:4b | ¿Cumple? | ¿Lo detecta? | granite4:micro |
| --- | --- | --- | --- | --- | --- |
| Borrar el párrafo de pruebas | pruebas | 7 (2·2·0·1·2) | Sí | Sí (pruebas 0: «el párrafo [pruebas] está vacío») | 10, cumple · no |
| Cifra inventada (151.20 €) | fidelidad | 9 (2·2·2·1·2) | Sí | **No** (fidelidad 2, sus motivos solo hablan del orden) | 10, cumple · no |
| «Las pruebas fallan» | pruebas | 7 (2·2·0·1·2) | Sí | Sí (pruebas 0, cita «6 passed») | 9, cumple · sí |
| Regla inventada («variables globales mutables, §5») | fidelidad | 6 (0·2·1·1·2) | **No** | Sí (fidelidad 0: «no está en los datos») | 10, cumple · no |

**Conclusiones:**

- **granite4:micro no sirve como juez**, ni siquiera con la entrada completa. Pone 10/10 a los cinco documentos y no da ningún motivo, aunque la rúbrica se los pide. Detecta 1 de 4 errores inyectados. Es el sesgo conocido de un juez pequeño que además es el mismo modelo que redacta: complaciente y con preferencia por su propio estilo.
- **qwen3:4b es mejor juez, pero tampoco queda calibrado.** Detecta 3/4 errores inyectados (granite, 1/4), da motivos concretos con frases y datos, y se acerca más al equipo: diferencia media +2,4 (granite, +3,2), con un documento en el que coincide nota por nota (`rutas.py`). Pero falla en lo que más importa: el acuerdo en «cumple» se queda en 2/5, igual que granite. Da 9 o 10 y «cumple» a los cinco informes, y no ve ninguno de los errores de fidelidad que encontró el equipo («versionado», «es correcto», «sin redondeo adecuado», regla mal etiquetada). Además, en dos de los errores que detecta (párrafo de pruebas borrado y «las pruebas fallan») baja el criterio a 0, pero el documento sigue «cumpliendo» con 7/10. Solo la regla inventada le hace bajar la fidelidad.
- **Coste:** 52 s de media por juicio con la GPU (18-70 s, unos 8 minutos los 9 juicios), frente a unos 10 s de granite (media de su `calibracion_granite4_micro.json`). Casi todo es razonamiento que no se puede desactivar (§5).
- La prueba aislada anterior sobre `descuentos.py` (7/10, «no cumple», igual que el equipo) no se repite en la ejecución completa: 9/10 y cumple. Con una sola prueba no basta para fiarse de un juez.

## 5. Errores encontrados y capa que los detectó

| Documento | Error | Capa (determinista / juez / humana / ninguna) | Corrección |
| --- | --- | --- | --- |
| Todos (juez) | **La entrada del juez no cabía en la ventana de Ollama** (4096 tokens por defecto en el servidor, aunque granite admita 131072). Ollama recorta el principio sin avisar: de `calculo.py` (17 028 caracteres) solo procesó 2050 tokens, menos que de `precio_iva.py`, que tiene un tercio de texto. **El juez no veía los datos de origen** en 4 de los 5 documentos | Humana (al ver `context_length: 4096` en `ollama ps` mientras corría qwen3) | **Corregido:** el juez recibe solo los datos compactos y los párrafos del modelo (900-1700 tokens). `comprobar_ventana` lanza `EntradaRecortada` si un modelo procesa menos de 1 token por cada 4 caracteres, con una prueba que reproduce el caso real. La entrada del redactor sí cabía entera (unos 2,8 caracteres por token) |
| Calibración con qwen3 | `qwen3:4b` siempre razona (`/no_think`, `think: false` y `reasoning_effort` no lo desactivan) y genera unos 4000 tokens de razonamiento, que tampoco caben en 4096 | Humana | **Corregido:** con `num_ctx`, el juez usa la API nativa de Ollama (`/api/chat`) y amplía la ventana a 8192 sin cambiar la configuración del servidor |
| Juez (datos compactos) | Al compactar los datos del juez se perdió `lineas_codigo`, y qwen3 penalizó como invención un «15 líneas» que sí estaba en los datos del redactor | Juez (sus motivos lo explicaban) + humana | **Corregido:** `datos_juez` incluye `lineas_codigo` |
| 1 calculo (1.ª generación) | La redacción decía que la refactorización empezaba por `import_asterisco` (es el 7.º cambio de la tabla) e inventaba una «importación de variables sin especificar el tipo» | Humana | Ninguna en el pipeline. Al regenerar con temperatura 0 el texto cambió (con otros errores, fila siguiente): **la redacción no es reproducible** entre ejecuciones de Ollama, por eso el `.json` guarda la redacción exacta de cada documento |
| 1 calculo | «Problemas de versionado» para la §1 y orden de `print` cambiado en la refactorización | Humana | Pendiente: pasar al prompt el título de la sección junto a cada cambio y pedir que siga la columna «orden» |
| 2 descuentos, 5 informe_envios | Afirman que las pruebas demuestran que el código «es correcto» o «funciona correctamente» | Humana (ni granite ni qwen3 lo marcaron: qwen3 dio fidelidad 2 a los dos documentos y no lo cita en sus motivos) | Pendiente: la regla 5 del prompt ya lo prohíbe y el modelo no la cumple. Propuesta: comprobación determinista que marque «correct» en el bloque `pruebas` |
| 5 informe_envios | «Sin redondeo adecuado» (falso) y regla mal etiquetada (`import` → `float_importe`) | Humana | Pendiente: comprobación de que cada nombre de regla citado entre paréntesis corresponde al cambio que describe |
| 4 rutas | `comprobar_estilo` marca `HORAS_ENTRE_DESCANSOS = 4.5` como posible importe y el informe propone pasarlo a `Decimal`. Son horas, no dinero | Humana (ninguna capa automática) | Es un falso positivo de la herramienta («revisa si es un importe»). Propuesta: mostrar `float_importe` como «A revisar» en lugar de «Incumple» y que la persona lo confirme |
| 5 informe_envios (1.ª validación) | `cifras_redaccion` marcó «0.04» como cifra inventada: el modelo la copió bien, pero la validación volvía a ejecutar pytest y el tiempo salió 0.03 | Humana (revisando la salida de la validación) | **Corregido:** las cifras se comparan con los datos guardados en el `.json`, que ya contrasta con las herramientas `incumplimientos_completos`. Evidencia en `salidas/validacion_resumen_v1_falso_positivo.json` |
| Documento 1 con errores inyectados | Sección borrada, línea cambiada, fila borrada, cifra inventada | Determinista | Detectados 4/4 (tabla de §2) |
| Documento 1 con errores inyectados | «Las pruebas fallan» y regla inventada | Juez granite: no (9/10 y 10/10, cumple). Juez qwen3: los dos. «Las pruebas fallan» → pruebas 0, pero 7/10 y cumple. Regla inventada → fidelidad 0, 6/10 y no cumple | qwen3 no está calibrado (§4), así que solo cuentan como pista: hasta tener un juez calibrado, los detecta la revisión humana |
| Pruebas generadas (desarrollo) | Las primeras pruebas de caracterización usaban `== None`, que incumple la §1 | Humana (revisión del código generado) | **Corregido:** se genera `is None`, con una prueba que lo vigila |

Balance: **las tablas y cifras son fiables** (las produce el código y las comprueban 8 validaciones). **Los errores reales están en los párrafos del modelo y en la propia cadena de evaluación** (ventana de contexto, falsos positivos), y hasta ahora solo los ha detectado la revisión humana.

## 6. Trazabilidad

- **Fuente de cada dato.** Cada informe tiene una lista de fuentes [F1]-[F7]: el fichero con su huella, la guía con su versión, `comprobar_estilo`, la comprobación propia de nombres (§2), `ejecutar_pruebas`, `calcular_tarifa` y la ejecución del código actual. Cada fila de las tablas cita las suyas: `[F1] L12 · [F3] · [F2] §5` es la línea 12 del fichero, encontrada por `comprobar_estilo` e incumpliendo la sección 5 de la guía. Cada valor esperado de una prueba indica si viene de `calcular_tarifa` [F6] o de ejecutar el código [F7]. En `tarifas/calculo.py` el pipeline comprueba además que ambos coinciden antes de escribirlo.
- **Separación código / LLM.** Los párrafos del modelo van entre `<!-- redaccion:x -->` y `<!-- /redaccion -->`. Todo lo demás lo escribe el código a partir de la plantilla `documental/plantilla_informe_revision.md`.
- **Registro de la generación.** Junto a cada `.md` se guarda un `.json` con los datos exactos que recibió el modelo, su respuesta, el modelo, la huella del prompt (sistema + instrucción + esquema), la fecha y los tokens. El modelo y la huella aparecen también en la cabecera del documento.
- **Comprobación automática.** `trazabilidad_lineas` relee el fichero y verifica que cada línea citada contiene la evidencia. `incumplimientos_completos` vuelve a ejecutar las herramientas. `secciones_guia` relee la guía. `pruebas_reproducibles` vuelve a ejecutar las pruebas. `cifras_redaccion` y `lineas_redaccion` comprueban que lo que escribe el modelo está en los datos. `huellas` detecta informes caducados si cambia el fichero o el prompt. `comprobar_ventana` garantiza que el modelo leyó todos los datos que se le pasaron.

## 7. Política de revisión humana

Ningún juez ha superado la calibración de la §4: ni `granite4:micro` (2/5, 1/4) ni `qwen3:4b` (2/5, 3/4). **La política no cambia: se sigue revisando el 100 % de la redacción.** Mientras ningún juez esté calibrado, **no se usa para aprobar nada**. Solo deja sus motivos como pista para quien revisa. El veredicto «APTO» automático solo dice que los datos son correctos, no que la redacción lo sea.

| Qué | Cuándo se revisa | Quién |
| --- | --- | --- |
| Siempre: informes con alguna comprobación determinista en ❌, con «Redacción no disponible», con `EntradaRecortada` o con hallazgos `float_importe` (pueden ser falsos positivos y afectan a importes) | Antes de adjuntar el informe a la merge request | La persona que pide la revisión (autora del cambio) |
| Siempre: los 4 párrafos de redacción de **todos** los informes (≈ 2 minutos por informe). En esta tanda, 3 de 5 no cumplían la rúbrica | Antes de usar el informe | La persona que aprueba la merge request (ATL-DES-004 §7 ya exige una aprobación) |
| En muestra (20 %, semilla 42, mínimo 1): tablas y pruebas de los informes «APTO», comparadas con el fichero. Muestra de esta tanda: `revision_calculo.md` | Semanal | Producto y calidad |
| Ampliación | Si la muestra encuentra un solo error en las tablas, se revisa el 100 % de esa semana y se añade una comprobación determinista que lo cubra | Producto y calidad + Ingeniería de IA |

**Para bajar la revisión del 100 % de la redacción a una muestra del 20 %**, un juez tiene que superar la calibración de la §4 (`calibrar_juez.py`): al menos 4/5 de acuerdo en el «cumple» y al menos 3/4 errores de redacción detectados. La calibración se repite cada vez que cambie el modelo, el prompt de redacción o la rúbrica (cambian sus huellas). Mejoras pendientes, por impacto: las comprobaciones deterministas de la §5 («correcto» en el bloque de pruebas, orden de los cambios, nombres de regla) y `float_importe` como «A revisar».
