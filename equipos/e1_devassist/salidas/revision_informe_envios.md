# Informe de revisión de código · documental/entradas/informe_envios.py

| Dato | Valor | Fuente |
| --- | --- | --- |
| Fichero revisado | `documental/entradas/informe_envios.py` (28 líneas, 4 funciones) | [F1] |
| Huella del fichero | `e27aafb5d760` | [F1] |
| Normativa aplicada | Guía de estilo de Python ATL-DES-004 v3.2 | [F2] |
| Incumplimientos | 15 | [F3] [F4] |
| Pruebas de caracterización | 4 (4 passed in 0.04s) | [F5] |
| Fecha de generación | 2026-12-18 09:36 | pipeline |
| Modelo de redacción | `granite4:micro` | pipeline |
| Huella del prompt de redacción | `610d2db574d9` | pipeline |

> Documento generado por el pipeline documental de DevAssist. Las tablas, cifras, líneas y resultados los calcula el código a partir de las herramientas; los párrafos marcados como redacción los escribe el modelo y no aportan datos nuevos. Requiere revisión humana antes de abrir la merge request (ATL-DES-004 §7).

## 1. Resumen

<!-- redaccion:resumen -->
El informe de revisión de código para el archivo 'documental/entradas/informe_envios.py' revela 15 incumplimientos de estilo y práctica, principalmente relacionados con la importación de módulos, uso de docstrings, tipos de variables, manejo de importes monetarios y excepciones, así como la utilización de 'print' en lugar de 'logging'. Además, se identifican problemas de nomenclatura y condiciones constantes. Las pruebas de caracterización pasaron con éxito, con un total de 4 casos exitosos en 0.04 segundos.
<!-- /redaccion -->

## 2. Cumplimiento por sección de la guía

| Sección de ATL-DES-004 | Incumplimientos | Estado | Fuente |
| --- | --- | --- | --- |
| §1 Versión y herramientas | 3 | ❌ Incumple | [F3] [F2] §1 |
| §2 Nombres | 1 | ❌ Incumple | [F4] [F2] §2 |
| §3 Tipos y documentación | 8 | ❌ Incumple | [F3] [F2] §3 |
| §4 Importes y cálculos monetarios | 1 | ❌ Incumple | [F3] [F2] §4 |
| §5 Errores y registro | 2 | ❌ Incumple | [F3] [F2] §5 |
| §6 Pruebas | 0 | No lo comprueba `comprobar_estilo`: se proponen 4 pruebas (sección 4) | [F5] [F2] §6 |
| §7 Control de versiones y revisión | 0 | No aplica a un fichero: se revisa en la merge request | [F2] §7 |

## 3. Incumplimientos detectados

| # | Línea | Regla | Sección | Detalle | Evidencia en el código | Fuente |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | `import_asterisco` | §1 | from statistics import * | `from statistics import *` | [F1] L2 · [F3] · [F2] §1 |
| 2 | 5 | `docstring` | §3 | total_facturado sin docstring | `def total_facturado(envios):` | [F1] L5 · [F3] · [F2] §3 |
| 3 | 5 | `tipos` | §3 | total_facturado: faltan anotaciones de tipo | `def total_facturado(envios):` | [F1] L5 · [F3] · [F2] §3 |
| 4 | 6 | `float_importe` | §4 | Literal float 0.0: revisa si es un importe (usa Decimal) | `total = 0.0` | [F1] L6 · [F3] · [F2] §4 |
| 5 | 7 | `nombre_corto` | §2 | Nombre de una letra «e» | `for e in envios:` | [F1] L7 · [F4] · [F2] §2 |
| 6 | 9 | `print` | §5 | Usa logging en lugar de print | `print("total facturado", total)` | [F1] L9 · [F3] · [F2] §5 |
| 7 | 13 | `docstring` | §3 | ticket_medio sin docstring | `def ticket_medio(envios):` | [F1] L13 · [F3] · [F2] §3 |
| 8 | 13 | `tipos` | §3 | ticket_medio: faltan anotaciones de tipo | `def ticket_medio(envios):` | [F1] L13 · [F3] · [F2] §3 |
| 9 | 16 | `except_generico` | §5 | except sin tipo | `except:` | [F1] L16 · [F3] · [F2] §5 |
| 10 | 20 | `docstring` | §3 | envios_urgentes sin docstring | `def envios_urgentes(envios, solo_pendientes=False):` | [F1] L20 · [F3] · [F2] §3 |
| 11 | 20 | `tipos` | §3 | envios_urgentes: faltan anotaciones de tipo | `def envios_urgentes(envios, solo_pendientes=False):` | [F1] L20 · [F3] · [F2] §3 |
| 12 | 21 | `comparacion_constante` | §1 | Usa «is» / «is not» o la condición directa | `res = [e for e in envios if e.get("urgente") == True]` | [F1] L21 · [F3] · [F2] §1 |
| 13 | 22 | `comparacion_constante` | §1 | Usa «is» / «is not» o la condición directa | `if solo_pendientes == True:` | [F1] L22 · [F3] · [F2] §1 |
| 14 | 27 | `docstring` | §3 | mediana_importes sin docstring | `def mediana_importes(envios):` | [F1] L27 · [F3] · [F2] §3 |
| 15 | 27 | `tipos` | §3 | mediana_importes: faltan anotaciones de tipo | `def mediana_importes(envios):` | [F1] L27 · [F3] · [F2] §3 |

<!-- redaccion:incumplimientos -->
Se identificaron varios incumplimientos de estilo y práctica en el código, incluyendo la importación de todo el módulo de 'statistics' (import_asterisco), la falta de anotaciones de tipo y docstrings para funciones como total_facturado, ticket_medio, envios_urgentes y mediana_importes. También se notificó el uso de 'print' en lugar de 'logging', y la representación de importes con 'float' sin redondeo adecuado. Además, se sugirió renombrar variables y funciones con nombres más descriptivos y evitar abreviaturas.
<!-- /redaccion -->

## 4. Pruebas propuestas y resultado

| # | Prueba | Llamada | Resultado esperado (comportamiento actual) | Fuente del esperado |
| --- | --- | --- | --- | --- |
| 1 | `test_01_total_facturado_suma_de_importes_con_float`: Suma de importes con float | `total_facturado([{'importe': 10.1}, {'importe': 20.2}])` | `30.3` | [F7] |
| 2 | `test_02_ticket_medio_lista_vacia_el_except_generico`: Lista vacía: el except genérico devuelve 0 | `ticket_medio([])` | `0` | [F7] |
| 3 | `test_03_envios_urgentes_urgentes_pendientes`: Urgentes pendientes | `envios_urgentes([{'urgente': True, 'estado': 'entregado'}, …` | `1` | [F7] |
| 4 | `test_04_mediana_importes_mediana_de_importes`: Mediana de importes | `mediana_importes([{'importe': 30}, {'importe': 10}, {'impor…` | `20` | [F7] |

**Resultado de `ejecutar_pruebas`:** ✅ pasan · `4 passed in 0.04s` [F5]

<!-- redaccion:pruebas -->
Las pruebas de caracterización validaron el comportamiento actual del código, asegurando que las funciones total_facturado, ticket_medio, envios_urgentes y mediana_importes funcionen correctamente con los datos de entrada proporcionados. Se confirmó que la función ticket_medio devuelve 0 cuando recibe una lista vacía, y que las demás funciones devuelven los resultados esperados para los casos de prueba especificados.
<!-- /redaccion -->

<details><summary>Código de las pruebas (4)</summary>

```python
"""Pruebas de caracterización generadas por el pipeline documental de DevAssist."""

from decimal import Decimal

import pytest

import importlib.util
import pathlib

FUENTE = '# informe de envios del dia (script de operaciones)\nfrom statistics import *\n\n\ndef total_facturado(envios):\n    total = 0.0\n    for e in envios:\n        total = total + e["importe"]\n    print("total facturado", total)\n    return round(total, 2)\n\n\ndef ticket_medio(envios):\n    try:\n        return round(total_facturado(envios) / len(envios), 2)\n    except:\n        return 0\n\n\ndef envios_urgentes(envios, solo_pendientes=False):\n    res = [e for e in envios if e.get("urgente") == True]\n    if solo_pendientes == True:\n        res = [e for e in res if e["estado"] != "entregado"]\n    return len(res)\n\n\ndef mediana_importes(envios):\n    return median([e["importe"] for e in envios])\n'
_RUTA = pathlib.Path(__file__).with_name('informe_envios.py')
_RUTA.write_text(FUENTE, encoding="utf-8")
_SPEC = importlib.util.spec_from_file_location('informe_envios', _RUTA)
modulo = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(modulo)


def test_01_total_facturado_suma_de_importes_con_float() -> None:
    """Suma de importes con float."""
    assert modulo.total_facturado([{'importe': 10.1}, {'importe': 20.2}]) == 30.3


def test_02_ticket_medio_lista_vacia_el_except_generico() -> None:
    """Lista vacía: el except genérico devuelve 0."""
    assert modulo.ticket_medio([]) == 0


def test_03_envios_urgentes_urgentes_pendientes() -> None:
    """Urgentes pendientes."""
    assert modulo.envios_urgentes([{'urgente': True, 'estado': 'entregado'}, {'urgente': True, 'estado': 'en ruta'}, {'urgente': False, 'estado': 'en ruta'}], solo_pendientes=True) == 1


def test_04_mediana_importes_mediana_de_importes() -> None:
    """Mediana de importes."""
    assert modulo.mediana_importes([{'importe': 30}, {'importe': 10}, {'importe': 20}]) == 20
```

</details>

## 5. Propuesta de refactorización

| Orden | Cambio | Líneas | Regla | Sección | Fuente |
| --- | --- | --- | --- | --- | --- |
| 1 | Representar los importes con `decimal.Decimal` y redondear con `ROUND_HALF_UP` solo al final | 6 | `float_importe` | §4 | [F2] §4 |
| 2 | Capturar la excepción concreta (por ejemplo `KeyError`) en lugar de `except:` | 16 | `except_generico` | §5 | [F2] §5 |
| 3 | Sustituir `print` por `logger = logging.getLogger(__name__)` | 9 | `print` | §5 | [F2] §5 |
| 4 | Añadir anotaciones de tipo a parámetros y retorno | 5, 13, 20, 27 | `tipos` | §3 | [F2] §3 |
| 5 | Añadir docstring en español con estilo Google (`Args:`, `Returns:`, `Raises:`) | 5, 13, 20, 27 | `docstring` | §3 | [F2] §3 |
| 6 | Renombrar con nombres del negocio en español y sin abreviaturas | 7 | `nombre_corto` | §2 | [F2] §2 |
| 7 | Importar explícitamente los nombres usados (ruff F403) | 2 | `import_asterisco` | §1 | [F2] §1 |
| 8 | Usar `is None` / `is not None` o la condición directa (ruff E711/E712) | 21, 22 | `comparacion_constante` | §1 | [F2] §1 |

<!-- redaccion:refactorizacion -->
La refactorización se llevará a cabo siguiendo el orden de los cambios enumerados, comenzando con la importación de solo los elementos necesarios del módulo 'statistics' (float_importe), capturar excepciones específicas en lugar de usar un bloque except genérico (except_generico), reemplazar el uso de 'print' por 'logging', agregar anotaciones de tipo y docstrings a las funciones (tipos y docstring), renombrar variables y funciones con nombres más descriptivos (nombre_corto), y ajustar condiciones constantes para usar 'is None' o 'is not None' (comparacion_constante).
<!-- /redaccion -->

**Orden de commits propuesto (Conventional Commits, ATL-DES-004 §7):**

1. `test: pruebas de caracterización de informe_envios.py`
2. `refactor: importes con Decimal y redondeo ROUND_HALF_UP`
3. `refactor: logging y excepciones concretas`
4. `refactor: anotaciones de tipo y docstrings`
5. `refactor: nombres del negocio sin abreviaturas`
6. `chore: imports explícitos, comparaciones y formato con black`

## 6. Fuentes

- [F1] `documental/entradas/informe_envios.py` (huella e27aafb5d760)
- [F2] `04_guia_estilo_python.md` (ATL-DES-004 v3.2)
- [F3] herramienta `comprobar_estilo` (equipos/e1_devassist/herramientas.py)
- [F4] comprobación propia `comprobar_nombres` (documental/analisis.py, §2 de la guía)
- [F5] herramienta `ejecutar_pruebas` (copia aislada del repositorio)
- [F7] ejecución del código actual (pruebas de caracterización)
- Secciones de [F2] citadas: §1 Versión y herramientas; §2 Nombres; §3 Tipos y documentación; §4 Importes y cálculos monetarios; §5 Errores y registro; §6 Pruebas; §7 Control de versiones y revisión
