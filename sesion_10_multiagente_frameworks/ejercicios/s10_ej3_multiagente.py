"""Sesión 10 - Ejercicio 3: flujo multiagente con LangGraph (investigador, redactor y revisor).

    investigador ──► redactor ──► revisor ──┬─► FIN (aprobado o máximo de revisiones)
                        ▲                   │
                        └───── correcciones ┘

    python sesion_10_multiagente_frameworks/ejercicios/s10_ej3_multiagente.py
"""

from __future__ import annotations

import sys
from functools import partial
from pathlib import Path
from typing import Callable, TypedDict

from langgraph.graph import END, START, StateGraph

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

MAX_REVISIONES = 2

SISTEMA_INVESTIGADOR = "Eres el investigador del equipo. No inventas: si un dato no está en los fragmentos, no lo anotas."
SISTEMA_REDACTOR = "Eres el redactor. Escribes respuestas claras y breves en español, basadas solo en las notas que te dan."
SISTEMA_REVISOR = "Eres el revisor. Compruebas que cada afirmación del borrador esté en las notas y lleve su fuente."


class Estado(TypedDict, total=False):
    pregunta: str
    notas: str
    borrador: str
    revision: str
    aprobado: bool
    iteraciones: int


def nodo_investigador(estado: Estado, buscar: Callable[[str], str]) -> dict:
    """Busca con ``buscar(pregunta)`` y pide al LLM unas notas con los datos relevantes y su fuente.
    Devuelve ``{"notas": ..., "iteraciones": 0}``."""
    pregunta = estado["pregunta"]
    fragmentos = buscar(pregunta)
    notas = llm.chat(
        f"Pregunta: {pregunta}\n\nFragmentos de la documentación:\n{fragmentos}\n\n"
        "Extrae en viñetas solo los datos que sirven para responder. Termina cada viñeta con su fuente entre corchetes.",
        sistema=SISTEMA_INVESTIGADOR)
    return {"notas": notas, "iteraciones": 0}


def nodo_redactor(estado: Estado) -> dict:
    """Redacta la respuesta a partir de las notas. Si hay una revisión anterior no aprobada, la incluye
    en el prompt como «Correcciones del revisor: …». Devuelve ``{"borrador": ...}``."""
    partes = [f"Pregunta: {estado['pregunta']}", f"Notas del investigador:\n{estado.get('notas', '')}"]
    if estado.get("revision") and not estado.get("aprobado"):
        partes.append(f"Borrador anterior:\n{estado.get('borrador', '')}")
        partes.append(f"Correcciones del revisor: {estado['revision']}")
    partes.append("Escribe la respuesta final usando solo las notas y citando las fuentes.")
    return {"borrador": llm.chat("\n\n".join(partes), sistema=SISTEMA_REDACTOR)}


def nodo_revisor(estado: Estado) -> dict:
    """Compara el borrador con las notas. El LLM debe responder «APROBADO» o una lista de correcciones.
    Devuelve ``{"revision": texto, "aprobado": texto empieza por APROBADO (sin distinguir mayúsculas),
    "iteraciones": iteraciones + 1}``."""
    revision = llm.chat(
        f"Notas:\n{estado.get('notas', '')}\n\nBorrador:\n{estado.get('borrador', '')}\n\n"
        "Si el borrador es fiel a las notas, cita las fuentes y responde a la pregunta, contesta solo APROBADO. "
        "Si no, enumera las correcciones necesarias.",
        sistema=SISTEMA_REVISOR)
    return {"revision": revision,
            "aprobado": revision.strip().upper().startswith("APROBADO"),
            "iteraciones": estado.get("iteraciones", 0) + 1}


def siguiente(estado: Estado) -> str:
    """Arista condicional tras el revisor: ``END`` si está aprobado o si ``iteraciones >= MAX_REVISIONES``;
    si no, ``"redactor"``."""
    if estado.get("aprobado") or estado.get("iteraciones", 0) >= MAX_REVISIONES:
        return END
    return "redactor"


def construir_grafo(buscar: Callable[[str], str]):
    """Grafo: START → investigador → redactor → revisor → (siguiente). Devuelve el grafo compilado."""
    grafo = StateGraph(Estado)
    grafo.add_node("investigador", partial(nodo_investigador, buscar=buscar))
    grafo.add_node("redactor", nodo_redactor)
    grafo.add_node("revisor", nodo_revisor)
    grafo.add_edge(START, "investigador")
    grafo.add_edge("investigador", "redactor")
    grafo.add_edge("redactor", "revisor")
    grafo.add_conditional_edges("revisor", siguiente, {"redactor": "redactor", END: END})
    return grafo.compile()


def ejecutar(pregunta: str, buscar: Callable[[str], str]) -> Estado:
    return construir_grafo(buscar).invoke({"pregunta": pregunta})


if __name__ == "__main__":
    from comun.herramientas import buscar_documentacion

    final = ejecutar("¿Qué tiene que incluir una solicitud de cambio normal y cuándo se presenta?", buscar_documentacion)
    print("NOTAS:\n", final["notas"], "\n\nRESPUESTA:\n", final["borrador"])
    print(f"\nRevisiones: {final['iteraciones']} · aprobado: {final['aprobado']}")
