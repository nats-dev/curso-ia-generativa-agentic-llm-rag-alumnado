# Informe de revisión de código · tarifas/calculo.py

| Dato | Valor | Fuente |
| --- | --- | --- |
| Fichero revisado | `tarifas/calculo.py` (41 líneas, 3 funciones) | [F1] |
| Huella del fichero | `63fbd90527e6` | [F1] |
| Normativa aplicada | Guía de estilo de Python ATL-DES-004 v3.2 | [F2] |
| Incumplimientos | 22 | [F3] [F4] |
| Pruebas de caracterización | 6 (6 passed in 0.08s) | [F5] |
| Fecha de generación | 2026-12-18 09:21 | pipeline |
| Modelo de redacción | `granite4:micro` | pipeline |
| Huella del prompt de redacción | `610d2db574d9` | pipeline |

> Documento generado por el pipeline documental de DevAssist. Las tablas, cifras, líneas y resultados los calcula el código a partir de las herramientas; los párrafos marcados como redacción los escribe el modelo y no aportan datos nuevos. Requiere revisión humana antes de abrir la merge request (ATL-DES-004 §7).

## 1. Resumen

<!-- redaccion:resumen -->
El archivo 'tarifas/calculo.py' contiene 22 incumplimientos de estilo y prácticas recomendadas. Los principales problemas incluyen el uso de importaciones genéricas, representación de importes monetarios con flotantes, falta de docstrings y anotaciones de tipo, uso de print en lugar de logging, y nombres de variables cortos e inespecíficos. Además, hay casos de comparación con constantes que podrían simplificarse.
<!-- /redaccion -->

## 2. Cumplimiento por sección de la guía

| Sección de ATL-DES-004 | Incumplimientos | Estado | Fuente |
| --- | --- | --- | --- |
| §1 Versión y herramientas | 3 | ❌ Incumple | [F3] [F2] §1 |
| §2 Nombres | 3 | ❌ Incumple | [F4] [F2] §2 |
| §3 Tipos y documentación | 6 | ❌ Incumple | [F3] [F2] §3 |
| §4 Importes y cálculos monetarios | 8 | ❌ Incumple | [F3] [F2] §4 |
| §5 Errores y registro | 2 | ❌ Incumple | [F3] [F2] §5 |
| §6 Pruebas | 0 | No lo comprueba `comprobar_estilo`: se proponen 6 pruebas (sección 4) | [F5] [F2] §6 |
| §7 Control de versiones y revisión | 0 | No aplica a un fichero: se revisa en la merge request | [F2] §7 |

## 3. Incumplimientos detectados

| # | Línea | Regla | Sección | Detalle | Evidencia en el código | Fuente |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 3 | `import_asterisco` | §1 | from tarifas.descuentos import * | `from tarifas.descuentos import *` | [F1] L3 · [F3] · [F2] §1 |
| 2 | 5 | `float_importe` | §4 | Literal float 0.62: revisa si es un importe (usa Decimal) | `PRECIOS_KM = {"furgoneta": 0.62, "rigido": 0.95, "trailer":…` | [F1] L5 · [F3] · [F2] §4 |
| 3 | 5 | `float_importe` | §4 | Literal float 0.95: revisa si es un importe (usa Decimal) | `PRECIOS_KM = {"furgoneta": 0.62, "rigido": 0.95, "trailer":…` | [F1] L5 · [F3] · [F2] §4 |
| 4 | 5 | `float_importe` | §4 | Literal float 1.38: revisa si es un importe (usa Decimal) | `PRECIOS_KM = {"furgoneta": 0.62, "rigido": 0.95, "trailer":…` | [F1] L5 · [F3] · [F2] §4 |
| 5 | 5 | `float_importe` | §4 | Literal float 1.62: revisa si es un importe (usa Decimal) | `PRECIOS_KM = {"furgoneta": 0.62, "rigido": 0.95, "trailer":…` | [F1] L5 · [F3] · [F2] §4 |
| 6 | 6 | `float_importe` | §4 | Literal float 7.5: revisa si es un importe (usa Decimal) | `RECARGO_COMBUSTIBLE = 7.5   # porcentaje` | [F1] L6 · [F3] · [F2] §4 |
| 7 | 9 | `docstring` | §3 | calc sin docstring | `def calc(tipo, km, kg, cliente=None, urgente=False):` | [F1] L9 · [F3] · [F2] §3 |
| 8 | 9 | `tipos` | §3 | calc: faltan anotaciones de tipo | `def calc(tipo, km, kg, cliente=None, urgente=False):` | [F1] L9 · [F3] · [F2] §3 |
| 9 | 12 | `print` | §5 | Usa logging en lugar de print | `print("tipo de vehiculo no valido: " + tipo)` | [F1] L12 · [F3] · [F2] §5 |
| 10 | 15 | `print` | §5 | Usa logging en lugar de print | `print("km incorrectos")` | [F1] L15 · [F3] · [F2] §5 |
| 11 | 17 | `nombre_corto` | §2 | Nombre de una letra «p» (se reasigna en L20, L23, L24, L26, L29) | `p = PRECIOS_KM[tipo] * km` | [F1] L17 · [F4] · [F2] §2 |
| 12 | 20 | `float_importe` | §4 | Literal float 0.02: revisa si es un importe (usa Decimal) | `p = p + (kg - 1000) * 0.02 * km / 100` | [F1] L20 · [F3] · [F2] §4 |
| 13 | 25 | `comparacion_constante` | §1 | Usa «is» / «is not» o la condición directa | `if urgente == True:` | [F1] L25 · [F3] · [F2] §1 |
| 14 | 26 | `float_importe` | §4 | Literal float 1.25: revisa si es un importe (usa Decimal) | `p = p * 1.25` | [F1] L26 · [F3] · [F2] §4 |
| 15 | 27 | `comparacion_constante` | §1 | Usa «is» / «is not» o la condición directa | `if cliente != None:` | [F1] L27 · [F3] · [F2] §1 |
| 16 | 28 | `nombre_corto` | §2 | Nombre de una letra «d» | `d = descuento_cliente(cliente)` | [F1] L28 · [F4] · [F2] §2 |
| 17 | 33 | `docstring` | §3 | calc_iva sin docstring | `def calc_iva(precio):` | [F1] L33 · [F3] · [F2] §3 |
| 18 | 33 | `tipos` | §3 | calc_iva: faltan anotaciones de tipo | `def calc_iva(precio):` | [F1] L33 · [F3] · [F2] §3 |
| 19 | 34 | `float_importe` | §4 | Literal float 1.21: revisa si es un importe (usa Decimal) | `return round(precio * 1.21, 2)` | [F1] L34 · [F3] · [F2] §4 |
| 20 | 37 | `docstring` | §3 | tabla sin docstring | `def tabla(tipo, kms):` | [F1] L37 · [F3] · [F2] §3 |
| 21 | 37 | `tipos` | §3 | tabla: faltan anotaciones de tipo | `def tabla(tipo, kms):` | [F1] L37 · [F3] · [F2] §3 |
| 22 | 39 | `nombre_corto` | §2 | Nombre de una letra «k» | `for k in kms:` | [F1] L39 · [F4] · [F2] §2 |

<!-- redaccion:incumplimientos -->
Los incumplimientos se refieren principalmente a la falta de uso de Decimal para representar importes monetarios, la ausencia de docstrings y anotaciones de tipo en funciones, el uso de print en lugar de logging, y la utilización de nombres de variables cortos e inespecíficos. También se mencionan problemas de versionado y comparaciones con constantes.
<!-- /redaccion -->

## 4. Pruebas propuestas y resultado

| # | Prueba | Llamada | Resultado esperado (comportamiento actual) | Fuente del esperado |
| --- | --- | --- | --- | --- |
| 1 | `test_01_calc_rigido_urgente_con_sobrepeso_y`: Rígido urgente con sobrepeso y cliente oro (ejemplo del REA… | `calc('rigido', 120, 1500, 'Nortia', urgente=True)` | `149.0` | [F6] |
| 2 | `test_02_calc_trayecto_corto_se_aplica_el`: Trayecto corto: se aplica el mínimo de 45 € antes del recar… | `calc('furgoneta', 10, 200)` | `48.38` | [F6] |
| 3 | `test_03_calc_trailer_sin_sobrepeso_con_cliente`: Tráiler sin sobrepeso con cliente bronce | `calc('trailer', 300, 800, 'HogarPlus')` | `427.25` | [F6] |
| 4 | `test_04_calc_tipo_de_vehiculo_no_valido`: Tipo de vehículo no válido devuelve None | `calc('avion', 100, 100)` | `None` | [F6] |
| 5 | `test_05_calc_kilometros_no_positivos_devuelven_none`: Kilómetros no positivos devuelven None | `calc('rigido', 0, 100)` | `None` | [F6] |
| 6 | `test_06_calc_iva_iva_general_del_21_sobre`: IVA general del 21 % sobre 100 | `calc_iva(100)` | `121.0` | [F7] |

**Resultado de `ejecutar_pruebas`:** ✅ pasan · `6 passed in 0.08s` [F5]

<!-- redaccion:pruebas -->
Las pruebas validan el comportamiento actual del código, asegurando que las funciones devuelvan los resultados esperados para diferentes escenarios, como el cálculo de tarifas con urgencia, sobrepeso y tipo de cliente, así como casos extremos como kilometraje no positivo y tipo de vehículo no válido.
<!-- /redaccion -->

<details><summary>Código de las pruebas (6)</summary>

```python
"""Pruebas de caracterización generadas por el pipeline documental de DevAssist."""

from decimal import Decimal

import pytest

import tarifas.calculo as modulo


def test_01_calc_rigido_urgente_con_sobrepeso_y() -> None:
    """Rígido urgente con sobrepeso y cliente oro (ejemplo del README)."""
    assert modulo.calc('rigido', 120, 1500, 'Nortia', urgente=True) == 149.0


def test_02_calc_trayecto_corto_se_aplica_el() -> None:
    """Trayecto corto: se aplica el mínimo de 45 € antes del recargo."""
    assert modulo.calc('furgoneta', 10, 200) == 48.38


def test_03_calc_trailer_sin_sobrepeso_con_cliente() -> None:
    """Tráiler sin sobrepeso con cliente bronce."""
    assert modulo.calc('trailer', 300, 800, 'HogarPlus') == 427.25


def test_04_calc_tipo_de_vehiculo_no_valido() -> None:
    """Tipo de vehículo no válido devuelve None."""
    assert modulo.calc('avion', 100, 100) is None


def test_05_calc_kilometros_no_positivos_devuelven_none() -> None:
    """Kilómetros no positivos devuelven None."""
    assert modulo.calc('rigido', 0, 100) is None


def test_06_calc_iva_iva_general_del_21_sobre() -> None:
    """IVA general del 21 % sobre 100."""
    assert modulo.calc_iva(100) == 121.0
```

</details>

## 5. Propuesta de refactorización

| Orden | Cambio | Líneas | Regla | Sección | Fuente |
| --- | --- | --- | --- | --- | --- |
| 1 | Representar los importes con `decimal.Decimal` y redondear con `ROUND_HALF_UP` solo al final | 5, 6, 20, 26, 34 | `float_importe` | §4 | [F2] §4 |
| 2 | Sustituir `print` por `logger = logging.getLogger(__name__)` | 12, 15 | `print` | §5 | [F2] §5 |
| 3 | Añadir anotaciones de tipo a parámetros y retorno | 9, 33, 37 | `tipos` | §3 | [F2] §3 |
| 4 | Añadir docstring en español con estilo Google (`Args:`, `Returns:`, `Raises:`) | 9, 33, 37 | `docstring` | §3 | [F2] §3 |
| 5 | Renombrar con nombres del negocio en español y sin abreviaturas | 17, 28, 39 | `nombre_corto` | §2 | [F2] §2 |
| 6 | Importar explícitamente los nombres usados (ruff F403) | 3 | `import_asterisco` | §1 | [F2] §1 |
| 7 | Usar `is None` / `is not None` o la condición directa (ruff E711/E712) | 25, 27 | `comparacion_constante` | §1 | [F2] §1 |

<!-- redaccion:refactorizacion -->
La refactorización se llevará a cabo siguiendo el orden de los cambios enumerados, comenzando con la sustitución de flotantes por Decimal, la adición de docstrings y anotaciones de tipo, el uso de logging en lugar de print, la renombración de variables a nombres más descriptivos y la importación explícita de nombres, así como la simplificación de comparaciones con constantes.
<!-- /redaccion -->

**Orden de commits propuesto (Conventional Commits, ATL-DES-004 §7):**

1. `test: pruebas de caracterización de calculo.py`
2. `refactor: importes con Decimal y redondeo ROUND_HALF_UP`
3. `refactor: logging y excepciones concretas`
4. `refactor: anotaciones de tipo y docstrings`
5. `refactor: nombres del negocio sin abreviaturas`
6. `chore: imports explícitos, comparaciones y formato con black`

## 6. Fuentes

- [F1] `tarifas/calculo.py` (huella 63fbd90527e6)
- [F2] `04_guia_estilo_python.md` (ATL-DES-004 v3.2)
- [F3] herramienta `comprobar_estilo` (equipos/e1_devassist/herramientas.py)
- [F4] comprobación propia `comprobar_nombres` (documental/analisis.py, §2 de la guía)
- [F5] herramienta `ejecutar_pruebas` (copia aislada del repositorio)
- [F6] herramienta `calcular_tarifa`
- [F7] ejecución del código actual (pruebas de caracterización)
- Secciones de [F2] citadas: §1 Versión y herramientas; §2 Nombres; §3 Tipos y documentación; §4 Importes y cálculos monetarios; §5 Errores y registro; §6 Pruebas; §7 Control de versiones y revisión
