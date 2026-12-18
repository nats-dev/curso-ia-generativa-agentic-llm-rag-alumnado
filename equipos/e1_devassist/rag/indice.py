"""Punto de conexión entre el agente DevAssist y el RAG del equipo (sesión 14).

``agente.asistente._buscador_por_defecto`` busca un módulo ``rag.indice`` con una función
``contexto(consulta, k)``. Si existe, el agente deja de usar el buscador común del curso
(que indexa todos los documentos de Atlántica) y pasa a usar el nuestro:

- solo las cinco fuentes aprobadas por el ADR-002 (``rag.busqueda.FUENTES_RAG``);
- troceado por secciones de máx. 1.500 caracteres con el código del documento (ADR-001);
- ``k = 3`` (ADR-003);
- índice Chroma persistente e incremental en ``indices/chroma`` (``python -m rag.ingesta``).

Con el LLM falso de las pruebas se usa otra colección, para no mezclar sus vectores con los
del modelo real en el índice de la demo.
"""

from __future__ import annotations

import entorno  # noqa: F401  (configura sys.path)
from comun import llm
from rag.busqueda import NOMBRE_COLECCION, buscar

K = 3  # ADR-003


def _coleccion() -> str:
    return f"{NOMBRE_COLECCION}_llm_falso" if llm.es_falso() else NOMBRE_COLECCION


def resultados(consulta: str, k: int = K) -> list[dict]:
    """Los ``k`` trozos más parecidos, como diccionarios (documento, sección, similitud, texto)."""
    return buscar(consulta, k, nombre=_coleccion())


def contexto(consulta: str, k: int = K) -> str:
    """Bloques numerados ``[n] documento › sección`` (mismo formato que el buscador común del curso,
    del que el agente extrae las fuentes que muestra la interfaz)."""
    return "\n\n".join(f"[{i}] {r['documento']} › {r['seccion']}\n{r['texto']}"
                       for i, r in enumerate(resultados(consulta, k), 1))
