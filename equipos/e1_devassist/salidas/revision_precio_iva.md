# Informe de revisión de código · documental/entradas/precio_iva.py

| Dato | Valor | Fuente |
| --- | --- | --- |
| Fichero revisado | `documental/entradas/precio_iva.py` (42 líneas, 2 funciones) | [F1] |
| Huella del fichero | `900fa588683d` | [F1] |
| Normativa aplicada | Guía de estilo de Python ATL-DES-004 v3.2 | [F2] |
| Incumplimientos | 0 | [F3] [F4] |
| Pruebas de caracterización | 4 (4 passed in 0.02s) | [F5] |
| Fecha de generación | 2026-12-18 09:28 | pipeline |
| Modelo de redacción | `granite4:micro` | pipeline |
| Huella del prompt de redacción | `610d2db574d9` | pipeline |

> Documento generado por el pipeline documental de DevAssist. Las tablas, cifras, líneas y resultados los calcula el código a partir de las herramientas; los párrafos marcados como redacción los escribe el modelo y no aportan datos nuevos. Requiere revisión humana antes de abrir la merge request (ATL-DES-004 §7).

## 1. Resumen

<!-- redaccion:resumen -->
El archivo 'documental/entradas/precio_iva.py' contiene 42 líneas de código y define dos funciones: 'precio_con_iva' y 'cuota_iva'. No se encuentran incumplimientos en el código.
<!-- /redaccion -->

## 2. Cumplimiento por sección de la guía

| Sección de ATL-DES-004 | Incumplimientos | Estado | Fuente |
| --- | --- | --- | --- |
| §1 Versión y herramientas | 0 | ✅ Sin incumplimientos detectados | [F3] [F2] §1 |
| §2 Nombres | 0 | ✅ Sin incumplimientos detectados | [F4] [F2] §2 |
| §3 Tipos y documentación | 0 | ✅ Sin incumplimientos detectados | [F3] [F2] §3 |
| §4 Importes y cálculos monetarios | 0 | ✅ Sin incumplimientos detectados | [F3] [F2] §4 |
| §5 Errores y registro | 0 | ✅ Sin incumplimientos detectados | [F3] [F2] §5 |
| §6 Pruebas | 0 | No lo comprueba `comprobar_estilo`: se proponen 4 pruebas (sección 4) | [F5] [F2] §6 |
| §7 Control de versiones y revisión | 0 | No aplica a un fichero: se revisa en la merge request | [F2] §7 |

## 3. Incumplimientos detectados

No se han detectado incumplimientos [F3] [F4].

<!-- redaccion:incumplimientos -->
Como 'total_incumplimientos' es 0 y 'incumplimientos' está vacío, no hay ningún problema o discrepancia en el código.
<!-- /redaccion -->

## 4. Pruebas propuestas y resultado

| # | Prueba | Llamada | Resultado esperado (comportamiento actual) | Fuente del esperado |
| --- | --- | --- | --- | --- |
| 1 | `test_01_precio_con_iva_iva_general_sobre_100`: IVA general sobre 100 | `precio_con_iva(Decimal('100'))` | `Decimal('121.00')` | [F7] |
| 2 | `test_02_precio_con_iva_iva_reducido_con_redondeo_final`: IVA reducido con redondeo final | `precio_con_iva(Decimal('19.99'), IVA_REDUCIDO)` | `Decimal('21.99')` | [F7] |
| 3 | `test_03_cuota_iva_cuota_de_iva_general`: Cuota de IVA general | `cuota_iva(Decimal('45.50'))` | `Decimal('9.56')` | [F7] |
| 4 | `test_04_precio_con_iva_base_negativa_lanza_valueerror`: Base negativa lanza ValueError | `precio_con_iva(Decimal('-1'))` | lanza `ValueError` | [F7] |

**Resultado de `ejecutar_pruebas`:** ✅ pasan · `4 passed in 0.02s` [F5]

<!-- redaccion:pruebas -->
Las pruebas de caracterización pasaron todas con éxito, con un total de 4 tests ejecutados en 0.02 segundos.
<!-- /redaccion -->

<details><summary>Código de las pruebas (4)</summary>

```python
"""Pruebas de caracterización generadas por el pipeline documental de DevAssist."""

from decimal import Decimal

import pytest

import importlib.util
import pathlib

FUENTE = '"""Cálculo de precios con IVA para la facturación de Faro."""\n\nimport logging\nfrom decimal import ROUND_HALF_UP, Decimal\n\nlogger = logging.getLogger(__name__)\nIVA_GENERAL = Decimal("0.21")\nIVA_REDUCIDO = Decimal("0.10")\nCENTIMO = Decimal("0.01")\n\n\ndef precio_con_iva(base: Decimal, tipo_iva: Decimal = IVA_GENERAL) -> Decimal:\n    """Calcula el precio con IVA.\n\n    Args:\n        base: Importe sin impuestos.\n        tipo_iva: Tipo de IVA expresado como fracción.\n\n    Returns:\n        Importe con IVA redondeado a 2 decimales.\n\n    Raises:\n        ValueError: Si la base es negativa.\n    """\n    if base < 0:\n        raise ValueError("La base no puede ser negativa")\n    total = base * (1 + tipo_iva)\n    return total.quantize(CENTIMO, rounding=ROUND_HALF_UP)\n\n\ndef cuota_iva(base: Decimal, tipo_iva: Decimal = IVA_GENERAL) -> Decimal:\n    """Calcula solo la cuota de IVA de un importe.\n\n    Args:\n        base: Importe sin impuestos.\n        tipo_iva: Tipo de IVA expresado como fracción.\n\n    Returns:\n        Cuota de IVA redondeada a 2 decimales.\n    """\n    logger.debug("Cuota de IVA calculada con tipo %s", tipo_iva)\n    return (base * tipo_iva).quantize(CENTIMO, rounding=ROUND_HALF_UP)\n'
_RUTA = pathlib.Path(__file__).with_name('precio_iva.py')
_RUTA.write_text(FUENTE, encoding="utf-8")
_SPEC = importlib.util.spec_from_file_location('precio_iva', _RUTA)
modulo = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(modulo)


def test_01_precio_con_iva_iva_general_sobre_100() -> None:
    """IVA general sobre 100."""
    assert modulo.precio_con_iva(Decimal('100')) == Decimal('121.00')


def test_02_precio_con_iva_iva_reducido_con_redondeo_final() -> None:
    """IVA reducido con redondeo final."""
    assert modulo.precio_con_iva(Decimal('19.99'), modulo.IVA_REDUCIDO) == Decimal('21.99')


def test_03_cuota_iva_cuota_de_iva_general() -> None:
    """Cuota de IVA general."""
    assert modulo.cuota_iva(Decimal('45.50')) == Decimal('9.56')


def test_04_precio_con_iva_base_negativa_lanza_valueerror() -> None:
    """Base negativa lanza ValueError."""
    with pytest.raises(ValueError):
        modulo.precio_con_iva(Decimal('-1'))
```

</details>

## 5. Propuesta de refactorización

No se propone refactorización: el fichero no tiene incumplimientos detectados.

<!-- redaccion:refactorizacion -->
Dado que no hay incumplimientos y las pruebas pasan, no se requiere refactorización. El código está conforme y funcional según las especificaciones.
<!-- /redaccion -->

**Orden de commits propuesto (Conventional Commits, ATL-DES-004 §7):**

1. `test: pruebas de caracterización de precio_iva.py`

## 6. Fuentes

- [F1] `documental/entradas/precio_iva.py` (huella 900fa588683d)
- [F2] `04_guia_estilo_python.md` (ATL-DES-004 v3.2)
- [F3] herramienta `comprobar_estilo` (equipos/e1_devassist/herramientas.py)
- [F4] comprobación propia `comprobar_nombres` (documental/analisis.py, §2 de la guía)
- [F5] herramienta `ejecutar_pruebas` (copia aislada del repositorio)
- [F7] ejecución del código actual (pruebas de caracterización)
- Secciones de [F2] citadas: §6 Pruebas; §7 Control de versiones y revisión
