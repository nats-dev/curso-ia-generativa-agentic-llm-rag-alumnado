"""Métricas de extremo a extremo del RAG (código del ejercicio 2 de la sesión 7).

Copiadas en el proyecto del equipo para no depender de las soluciones de los
ejercicios de cada persona. Se miden por separado la recuperación y la generación.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Callable

NO_CONSTA = "no consta"


@dataclass
class Resultado:
    """Lo que devuelve el sistema RAG que se evalúa."""

    texto: str
    documentos: list[str]  # documento de cada fragmento recuperado, en orden ([1], [2], ...)


def _normal(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def se_abstiene(texto: str) -> bool:
    """True si la respuesta contiene «no consta» (sin distinguir mayúsculas ni tildes)."""
    return NO_CONSTA in _normal(texto)


def documentos_citados(texto: str, documentos: list[str]) -> set[str]:
    """Documentos de los fragmentos citados con [n] (n desde 1). Se ignoran números fuera de rango."""
    return {documentos[int(n) - 1] for n in re.findall(r"\[(\d+)\]", texto) if 1 <= int(n) <= len(documentos)}


def cobertura(respuesta: str, esperado: str) -> float:
    """Proporción de términos de más de 3 caracteres del texto esperado que aparecen en la respuesta."""
    terminos = [t.strip(".,;:¿?¡!()[]\"'«»") for t in _normal(esperado).split()]
    terminos = [t for t in terminos if len(t) > 3]
    if not terminos:
        return 1.0
    normalizada = _normal(respuesta)
    return sum(t in normalizada for t in terminos) / len(terminos)


def evaluar_pregunta(pregunta: dict, resultado: Resultado) -> dict:
    """Con fuente: recuperación, cita y cobertura. Sin fuente: abstención."""
    fuente = pregunta.get("fuente")
    if fuente is None:
        return {"id": pregunta["id"], "abstencion_correcta": se_abstiene(resultado.texto)}
    return {
        "id": pregunta["id"],
        "recuperacion_hit": fuente in resultado.documentos,
        "cita_correcta": fuente in documentos_citados(resultado.texto, resultado.documentos),
        "cobertura_respuesta": cobertura(resultado.texto, pregunta.get("respuesta", "")),
    }


def agregar(por_pregunta: list[dict]) -> dict[str, float]:
    """Media (3 decimales) de cada métrica sobre las preguntas en las que aparece."""
    valores: dict[str, list[float]] = {}
    for fila in por_pregunta:
        for clave, valor in fila.items():
            if clave != "id" and isinstance(valor, (bool, int, float)):
                valores.setdefault(clave, []).append(float(valor))
    return {clave: round(sum(v) / len(v), 3) for clave, v in valores.items()}


def checklist(metricas: dict[str, float], umbrales: dict[str, float]) -> list[dict]:
    """Una fila por umbral: ``{"criterio", "valor", "umbral", "cumple"}``."""
    return [{"criterio": c, "valor": metricas.get(c), "umbral": u,
             "cumple": metricas.get(c) is not None and metricas[c] >= u} for c, u in umbrales.items()]


def evaluar(responder: Callable[[str], Resultado], preguntas: list[dict]) -> tuple[list[dict], dict[str, float]]:
    """Ejecuta el sistema con todas las preguntas y devuelve ``(por_pregunta, agregado)``."""
    por_pregunta = [evaluar_pregunta(p, responder(p["pregunta"])) for p in preguntas]
    return por_pregunta, agregar(por_pregunta)
