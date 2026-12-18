# Informe de revisión de código · documental/entradas/rutas.py

| Dato | Valor | Fuente |
| --- | --- | --- |
| Fichero revisado | `documental/entradas/rutas.py` (42 líneas, 4 funciones) | [F1] |
| Huella del fichero | `dc87410bcae4` | [F1] |
| Normativa aplicada | Guía de estilo de Python ATL-DES-004 v3.2 | [F2] |
| Incumplimientos | 6 | [F3] [F4] |
| Pruebas de caracterización | 5 (5 passed in 0.03s) | [F5] |
| Fecha de generación | 2026-12-18 09:31 | pipeline |
| Modelo de redacción | `granite4:micro` | pipeline |
| Huella del prompt de redacción | `610d2db574d9` | pipeline |

> Documento generado por el pipeline documental de DevAssist. Las tablas, cifras, líneas y resultados los calcula el código a partir de las herramientas; los párrafos marcados como redacción los escribe el modelo y no aportan datos nuevos. Requiere revisión humana antes de abrir la merge request (ATL-DES-004 §7).

## 1. Resumen

<!-- redaccion:resumen -->
El archivo 'documental/entradas/rutas.py' contiene 42 líneas de código y define las funciones 'distancia_total', 'horas_conduccion', 'descansos_obligatorios' y 'resumen_ruta'. Se han identificado un total de 6 incumplimientos en el código.
<!-- /redaccion -->

## 2. Cumplimiento por sección de la guía

| Sección de ATL-DES-004 | Incumplimientos | Estado | Fuente |
| --- | --- | --- | --- |
| §1 Versión y herramientas | 2 | ❌ Incumple | [F3] [F2] §1 |
| §2 Nombres | 1 | ❌ Incumple | [F4] [F2] §2 |
| §3 Tipos y documentación | 2 | ❌ Incumple | [F3] [F2] §3 |
| §4 Importes y cálculos monetarios | 1 | ❌ Incumple | [F3] [F2] §4 |
| §5 Errores y registro | 0 | ✅ Sin incumplimientos detectados | [F3] [F2] §5 |
| §6 Pruebas | 0 | No lo comprueba `comprobar_estilo`: se proponen 5 pruebas (sección 4) | [F5] [F2] §6 |
| §7 Control de versiones y revisión | 0 | No aplica a un fichero: se revisa en la merge request | [F2] §7 |

## 3. Incumplimientos detectados

| # | Línea | Regla | Sección | Detalle | Evidencia en el código | Fuente |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 5 | `float_importe` | §4 | Literal float 4.5: revisa si es un importe (usa Decimal) | `HORAS_ENTRE_DESCANSOS = 4.5` | [F1] L5 · [F3] · [F2] §4 |
| 2 | 20 | `docstring` | §3 | horas_conduccion sin docstring | `def horas_conduccion(tipo, km):` | [F1] L20 · [F3] · [F2] §3 |
| 3 | 20 | `tipos` | §3 | horas_conduccion: faltan anotaciones de tipo | `def horas_conduccion(tipo, km):` | [F1] L20 · [F3] · [F2] §3 |
| 4 | 21 | `comparacion_constante` | §1 | Usa «is» / «is not» o la condición directa | `if VELOCIDAD_MEDIA_KMH.get(tipo) == None:` | [F1] L21 · [F3] · [F2] §1 |
| 5 | 41 | `nombre_corto` | §2 | Nombre de una letra «h» | `h = horas_conduccion(tipo, km)` | [F1] L41 · [F4] · [F2] §2 |
| 6 | 42 | `longitud` | §1 | 117 caracteres (máximo 100) | `return f"Ruta de {km} km en {tipo}: {h} horas de conduccion…` | [F1] L42 · [F3] · [F2] §1 |

<!-- redaccion:incumplimientos -->
Los incumplimientos se encuentran en las siguientes líneas: 5 (regla float_importe), 20 (reglas docstring, tipos), 21 (regla comparacion_constante), 41 (regla nombre_corto) y 42 (regla longitud). Estos incumplimientos afectan a diferentes secciones como 'Importes y cálculos monetarios', 'Tipos y documentación', 'Versión y herramientas' y 'Nombres'.
<!-- /redaccion -->

## 4. Pruebas propuestas y resultado

| # | Prueba | Llamada | Resultado esperado (comportamiento actual) | Fuente del esperado |
| --- | --- | --- | --- | --- |
| 1 | `test_01_distancia_total_suma_de_tramos`: Suma de tramos | `distancia_total([120.5, 80, 45.5])` | `246.0` | [F7] |
| 2 | `test_02_horas_conduccion_horas_de_un_rigido_a`: Horas de un rígido a 70 km/h | `horas_conduccion('rigido', 350)` | `5.0` | [F7] |
| 3 | `test_03_descansos_obligatorios_dos_descansos_en_9_2`: Dos descansos en 9,2 horas | `descansos_obligatorios(9.2)` | `2` | [F7] |
| 4 | `test_04_horas_conduccion_tipo_de_vehiculo_no_valido`: Tipo de vehículo no válido lanza ValueError | `horas_conduccion('patinete', 10)` | lanza `ValueError` | [F7] |
| 5 | `test_05_resumen_ruta_resumen_de_una_ruta_de`: Resumen de una ruta de tráiler | `resumen_ruta('trailer', [300, 150])` | `'Ruta de 450 km en trailer: 6.92 horas de conduccion y 1 de…` | [F7] |

**Resultado de `ejecutar_pruebas`:** ✅ pasan · `5 passed in 0.03s` [F5]

<!-- redaccion:pruebas -->
Las pruebas realizadas pasan con éxito, mostrando un total de 5 pruebas exitosas en 0.03 segundos. Las pruebas cubren diferentes escenarios como la suma de tramos, horas de conducción, descansos, tipo de vehículo no válido y resumen de una ruta.
<!-- /redaccion -->

<details><summary>Código de las pruebas (5)</summary>

```python
"""Pruebas de caracterización generadas por el pipeline documental de DevAssist."""

from decimal import Decimal

import pytest

import importlib.util
import pathlib

FUENTE = '# utilidades de rutas para la planificacion de Faro\nimport math\n\nVELOCIDAD_MEDIA_KMH = {"furgoneta": 80, "rigido": 70, "trailer": 65, "frigorifico": 65}\nHORAS_ENTRE_DESCANSOS = 4.5\n\n\ndef distancia_total(tramos: list[float]) -> float:\n    """Suma los kilómetros de todos los tramos de una ruta.\n\n    Args:\n        tramos: Kilómetros de cada tramo.\n\n    Returns:\n        Kilómetros totales.\n    """\n    return sum(tramos)\n\n\ndef horas_conduccion(tipo, km):\n    if VELOCIDAD_MEDIA_KMH.get(tipo) == None:\n        raise ValueError("tipo de vehiculo no valido")\n    return round(km / VELOCIDAD_MEDIA_KMH[tipo], 2)\n\n\ndef descansos_obligatorios(horas: float) -> int:\n    """Número de descansos de 45 minutos según las horas de conducción.\n\n    Args:\n        horas: Horas de conducción.\n\n    Returns:\n        Descansos obligatorios.\n    """\n    return math.floor(horas / HORAS_ENTRE_DESCANSOS)\n\n\ndef resumen_ruta(tipo: str, tramos: list[float]) -> str:\n    """Texto breve con la distancia, las horas y los descansos de una ruta."""\n    km = distancia_total(tramos)\n    h = horas_conduccion(tipo, km)\n    return f"Ruta de {km} km en {tipo}: {h} horas de conduccion y {descansos_obligatorios(h)} descansos obligatorios"\n'
_RUTA = pathlib.Path(__file__).with_name('rutas.py')
_RUTA.write_text(FUENTE, encoding="utf-8")
_SPEC = importlib.util.spec_from_file_location('rutas', _RUTA)
modulo = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(modulo)


def test_01_distancia_total_suma_de_tramos() -> None:
    """Suma de tramos."""
    assert modulo.distancia_total([120.5, 80, 45.5]) == 246.0


def test_02_horas_conduccion_horas_de_un_rigido_a() -> None:
    """Horas de un rígido a 70 km/h."""
    assert modulo.horas_conduccion('rigido', 350) == 5.0


def test_03_descansos_obligatorios_dos_descansos_en_9_2() -> None:
    """Dos descansos en 9,2 horas."""
    assert modulo.descansos_obligatorios(9.2) == 2


def test_04_horas_conduccion_tipo_de_vehiculo_no_valido() -> None:
    """Tipo de vehículo no válido lanza ValueError."""
    with pytest.raises(ValueError):
        modulo.horas_conduccion('patinete', 10)


def test_05_resumen_ruta_resumen_de_una_ruta_de() -> None:
    """Resumen de una ruta de tráiler."""
    assert modulo.resumen_ruta('trailer', [300, 150]) == 'Ruta de 450 km en trailer: 6.92 horas de conduccion y 1 descansos obligatorios'
```

</details>

## 5. Propuesta de refactorización

| Orden | Cambio | Líneas | Regla | Sección | Fuente |
| --- | --- | --- | --- | --- | --- |
| 1 | Representar los importes con `decimal.Decimal` y redondear con `ROUND_HALF_UP` solo al final | 5 | `float_importe` | §4 | [F2] §4 |
| 2 | Añadir anotaciones de tipo a parámetros y retorno | 20 | `tipos` | §3 | [F2] §3 |
| 3 | Añadir docstring en español con estilo Google (`Args:`, `Returns:`, `Raises:`) | 20 | `docstring` | §3 | [F2] §3 |
| 4 | Renombrar con nombres del negocio en español y sin abreviaturas | 41 | `nombre_corto` | §2 | [F2] §2 |
| 5 | Usar `is None` / `is not None` o la condición directa (ruff E711/E712) | 21 | `comparacion_constante` | §1 | [F2] §1 |
| 6 | Reformatear con `black` a 100 caracteres por línea | 42 | `longitud` | §1 | [F2] §1 |

<!-- redaccion:refactorizacion -->
Se proponen los siguientes cambios para refactorizar el código: 1) Representar importes con decimal.Decimal y redondear solo al final; 2) Añadir anotaciones de tipo a parámetros y retorno; 3) Añadir docstring en español con estilo Google; 4) Renombrar con nombres del negocio en español sin abreviaturas; 5) Usar is None / is not None o la condición directa; 6) Reformatear con black a 100 caracteres por línea.
<!-- /redaccion -->

**Orden de commits propuesto (Conventional Commits, ATL-DES-004 §7):**

1. `test: pruebas de caracterización de rutas.py`
2. `refactor: importes con Decimal y redondeo ROUND_HALF_UP`
3. `refactor: anotaciones de tipo y docstrings`
4. `refactor: nombres del negocio sin abreviaturas`
5. `chore: imports explícitos, comparaciones y formato con black`

## 6. Fuentes

- [F1] `documental/entradas/rutas.py` (huella dc87410bcae4)
- [F2] `04_guia_estilo_python.md` (ATL-DES-004 v3.2)
- [F3] herramienta `comprobar_estilo` (equipos/e1_devassist/herramientas.py)
- [F4] comprobación propia `comprobar_nombres` (documental/analisis.py, §2 de la guía)
- [F5] herramienta `ejecutar_pruebas` (copia aislada del repositorio)
- [F7] ejecución del código actual (pruebas de caracterización)
- Secciones de [F2] citadas: §1 Versión y herramientas; §2 Nombres; §3 Tipos y documentación; §4 Importes y cálculos monetarios; §6 Pruebas; §7 Control de versiones y revisión
