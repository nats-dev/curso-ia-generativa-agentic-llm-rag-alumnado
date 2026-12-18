"""Hace importables los módulos del equipo (``agente``, ``rag``, ``evals``, ``entorno``) y del curso en las pruebas.

El LLM falso lo activa el ``conftest.py`` de la raíz del curso, que se carga también al ejecutar
``pytest`` desde ``equipos/e1_devassist/`` (el ``pytest.ini`` está en la raíz).
"""

import sys
from pathlib import Path

DIR_EQUIPO = Path(__file__).resolve().parents[1]
RAIZ = Path(__file__).resolve().parents[3]
for ruta in (str(RAIZ), str(DIR_EQUIPO)):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

import entorno  # noqa: E402,F401
