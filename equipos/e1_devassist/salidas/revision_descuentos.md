# Informe de revisión de código · tarifas/descuentos.py

| Dato | Valor | Fuente |
| --- | --- | --- |
| Fichero revisado | `tarifas/descuentos.py` (15 líneas, 1 funciones) | [F1] |
| Huella del fichero | `185e2319a60b` | [F1] |
| Normativa aplicada | Guía de estilo de Python ATL-DES-004 v3.2 | [F2] |
| Incumplimientos | 7 | [F3] [F4] |
| Pruebas de caracterización | 4 (4 passed in 0.04s) | [F5] |
| Fecha de generación | 2026-12-18 09:25 | pipeline |
| Modelo de redacción | `granite4:micro` | pipeline |
| Huella del prompt de redacción | `610d2db574d9` | pipeline |

> Documento generado por el pipeline documental de DevAssist. Las tablas, cifras, líneas y resultados los calcula el código a partir de las herramientas; los párrafos marcados como redacción los escribe el modelo y no aportan datos nuevos. Requiere revisión humana antes de abrir la merge request (ATL-DES-004 §7).

## 1. Resumen

<!-- redaccion:resumen -->
El archivo 'tarifas/descuentos.py' contiene 15 líneas de código y una función 'descuento_cliente'. Se han identificado 7 incumplimientos en total, distribuidos en 4 secciones de la guía de estilo. Las pruebas de caracterización pasan todas con éxito, mostrando que el comportamiento actual del código es correcto.
<!-- /redaccion -->

## 2. Cumplimiento por sección de la guía

| Sección de ATL-DES-004 | Incumplimientos | Estado | Fuente |
| --- | --- | --- | --- |
| §1 Versión y herramientas | 0 | ✅ Sin incumplimientos detectados | [F3] [F2] §1 |
| §2 Nombres | 1 | ❌ Incumple | [F4] [F2] §2 |
| §3 Tipos y documentación | 2 | ❌ Incumple | [F3] [F2] §3 |
| §4 Importes y cálculos monetarios | 3 | ❌ Incumple | [F3] [F2] §4 |
| §5 Errores y registro | 1 | ❌ Incumple | [F3] [F2] §5 |
| §6 Pruebas | 0 | No lo comprueba `comprobar_estilo`: se proponen 4 pruebas (sección 4) | [F5] [F2] §6 |
| §7 Control de versiones y revisión | 0 | No aplica a un fichero: se revisa en la merge request | [F2] §7 |

## 3. Incumplimientos detectados

| # | Línea | Regla | Sección | Detalle | Evidencia en el código | Fuente |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 7 | `float_importe` | §4 | Literal float 0.04: revisa si es un importe (usa Decimal) | `DESCUENTOS = {"oro": 0.12, "plata": 0.08, "bronce": 0.04}` | [F1] L7 · [F3] · [F2] §4 |
| 2 | 7 | `float_importe` | §4 | Literal float 0.08: revisa si es un importe (usa Decimal) | `DESCUENTOS = {"oro": 0.12, "plata": 0.08, "bronce": 0.04}` | [F1] L7 · [F3] · [F2] §4 |
| 3 | 7 | `float_importe` | §4 | Literal float 0.12: revisa si es un importe (usa Decimal) | `DESCUENTOS = {"oro": 0.12, "plata": 0.08, "bronce": 0.04}` | [F1] L7 · [F3] · [F2] §4 |
| 4 | 10 | `docstring` | §3 | descuento_cliente sin docstring | `def descuento_cliente(c):` | [F1] L10 · [F3] · [F2] §3 |
| 5 | 10 | `nombre_corto` | §2 | Nombre de una letra «c» | `def descuento_cliente(c):` | [F1] L10 · [F4] · [F2] §2 |
| 6 | 10 | `tipos` | §3 | descuento_cliente: faltan anotaciones de tipo | `def descuento_cliente(c):` | [F1] L10 · [F3] · [F2] §3 |
| 7 | 14 | `except_generico` | §5 | except sin tipo | `except:` | [F1] L14 · [F3] · [F2] §5 |

<!-- redaccion:incumplimientos -->
Los incumplimientos se relacionan principalmente con la sección 'Importes y cálculos monetarios' (3 incumplimientos), donde se sugiere usar `decimal.Decimal` en lugar de `float` para representar importes financieros. También se menciona la necesidad de añadir anotaciones de tipo, una docstring y un nombre más descriptivo para la función.
<!-- /redaccion -->

## 4. Pruebas propuestas y resultado

| # | Prueba | Llamada | Resultado esperado (comportamiento actual) | Fuente del esperado |
| --- | --- | --- | --- | --- |
| 1 | `test_01_descuento_cliente_cliente_oro_con_mayusculas`: Cliente oro con mayúsculas | `descuento_cliente('Nortia')` | `0.12` | [F7] |
| 2 | `test_02_descuento_cliente_cliente_plata`: Cliente plata | `descuento_cliente('frescamar')` | `0.08` | [F7] |
| 3 | `test_03_descuento_cliente_cliente_sin_nivel_sin_descuento`: Cliente sin nivel: sin descuento | `descuento_cliente('Desconocido')` | `0` | [F7] |
| 4 | `test_04_descuento_cliente_cliente_none_el_except_generico`: Cliente None: el except genérico oculta el AttributeError | `descuento_cliente(None)` | `0` | [F7] |

**Resultado de `ejecutar_pruebas`:** ✅ pasan · `4 passed in 0.04s` [F5]

<!-- redaccion:pruebas -->
Las pruebas de caracterización validan el comportamiento actual de la función 'descuento_cliente' con diferentes entradas, como 'Nortia', 'frescamar', 'Desconocido' y 'None'. Todas las pruebas pasan correctamente, confirmando que el código funciona según lo esperado.
<!-- /redaccion -->

<details><summary>Código de las pruebas (4)</summary>

```python
"""Pruebas de caracterización generadas por el pipeline documental de DevAssist."""

from decimal import Decimal

import pytest

import tarifas.descuentos as modulo


def test_01_descuento_cliente_cliente_oro_con_mayusculas() -> None:
    """Cliente oro con mayúsculas."""
    assert modulo.descuento_cliente('Nortia') == 0.12


def test_02_descuento_cliente_cliente_plata() -> None:
    """Cliente plata."""
    assert modulo.descuento_cliente('frescamar') == 0.08


def test_03_descuento_cliente_cliente_sin_nivel_sin_descuento() -> None:
    """Cliente sin nivel: sin descuento."""
    assert modulo.descuento_cliente('Desconocido') == 0


def test_04_descuento_cliente_cliente_none_el_except_generico() -> None:
    """Cliente None: el except genérico oculta el AttributeError."""
    assert modulo.descuento_cliente(None) == 0
```

</details>

## 5. Propuesta de refactorización

| Orden | Cambio | Líneas | Regla | Sección | Fuente |
| --- | --- | --- | --- | --- | --- |
| 1 | Representar los importes con `decimal.Decimal` y redondear con `ROUND_HALF_UP` solo al final | 7 | `float_importe` | §4 | [F2] §4 |
| 2 | Capturar la excepción concreta (por ejemplo `KeyError`) en lugar de `except:` | 14 | `except_generico` | §5 | [F2] §5 |
| 3 | Añadir anotaciones de tipo a parámetros y retorno | 10 | `tipos` | §3 | [F2] §3 |
| 4 | Añadir docstring en español con estilo Google (`Args:`, `Returns:`, `Raises:`) | 10 | `docstring` | §3 | [F2] §3 |
| 5 | Renombrar con nombres del negocio en español y sin abreviaturas | 10 | `nombre_corto` | §2 | [F2] §2 |

<!-- redaccion:refactorizacion -->
La refactorización se llevará a cabo en el orden especificado, abordando primero el incumplimiento 'float_importe' en la sección '§4', luego 'except_generico' en '§5', seguido de 'tipos' en '§3', 'docstring' en '§3', y finalmente 'nombre_corto' en '§2'. Estos cambios mejorarán la calidad y legibilidad del código sin alterar su comportamiento.
<!-- /redaccion -->

**Orden de commits propuesto (Conventional Commits, ATL-DES-004 §7):**

1. `test: pruebas de caracterización de descuentos.py`
2. `refactor: importes con Decimal y redondeo ROUND_HALF_UP`
3. `refactor: logging y excepciones concretas`
4. `refactor: anotaciones de tipo y docstrings`
5. `refactor: nombres del negocio sin abreviaturas`

## 6. Fuentes

- [F1] `tarifas/descuentos.py` (huella 185e2319a60b)
- [F2] `04_guia_estilo_python.md` (ATL-DES-004 v3.2)
- [F3] herramienta `comprobar_estilo` (equipos/e1_devassist/herramientas.py)
- [F4] comprobación propia `comprobar_nombres` (documental/analisis.py, §2 de la guía)
- [F5] herramienta `ejecutar_pruebas` (copia aislada del repositorio)
- [F7] ejecución del código actual (pruebas de caracterización)
- Secciones de [F2] citadas: §2 Nombres; §3 Tipos y documentación; §4 Importes y cálculos monetarios; §5 Errores y registro; §6 Pruebas; §7 Control de versiones y revisión
