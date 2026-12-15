"""Sesión 6 - Ejercicio 3: métricas de recuperación (hit@k y MRR) y tabla comparativa.

    python sesion_06_embeddings_busqueda/ejercicios/s06_ej3_metricas.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import fmean
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

RUTA_PREGUNTAS = Path(__file__).resolve().parents[2] / "datos" / "atlantica" / "evaluacion" / "preguntas_rag.jsonl"


def acierto_en_k(documentos: list[str], relevante: str, k: int) -> bool:
    """¿Aparece el documento relevante en alguna de las ``k`` primeras posiciones?"""
    return any(doc == relevante for doc in documentos[:k])


def rango_reciproco(documentos: list[str], relevante: str) -> float:
    """1/posición del primer acierto (la primera posición es 1); 0 si no hay acierto."""
    for posicion, doc in enumerate(documentos, start=1):
        if doc == relevante:
            return 1 / posicion
    return 0.0


def cargar_preguntas(ruta: Path = RUTA_PREGUNTAS) -> list[dict]:
    """Lee el JSONL y se queda solo con las preguntas que tienen documento fuente."""
    preguntas = []
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        pregunta = json.loads(linea)
        if pregunta.get("fuente"):
            preguntas.append(pregunta)
    return preguntas


def evaluar(buscar: Callable[[str, int], list], preguntas: list[dict], k: int = 5) -> dict:
    """Pasa todas las preguntas por ``buscar`` y calcula hit@k, MRR (3 decimales) y los ids fallados."""
    if not preguntas:
        return {"hit@k": 0.0, "mrr": 0.0, "fallos": []}

    aciertos: list[bool] = []
    reciprocos: list[float] = []
    for pregunta in preguntas:
        recuperados = [trozo.documento for trozo, _ in buscar(pregunta["pregunta"], k)]
        aciertos.append(acierto_en_k(recuperados, pregunta["fuente"], k))
        reciprocos.append(rango_reciproco(recuperados, pregunta["fuente"]))

    return {
        "hit@k": round(fmean(aciertos), 3),
        "mrr": round(fmean(reciprocos), 3),
        "fallos": [p["id"] for p, ok in zip(preguntas, aciertos) if not ok],
    }


def _fila(*celdas: str) -> str:
    return "| " + " | ".join(celdas) + " |"


def tabla(resultados: dict[str, dict], k: int) -> str:
    """Tabla Markdown con una fila por estrategia (en el orden recibido)."""
    lineas = [_fila("Estrategia", f"Hit@{k}", "MRR", "Fallos"), _fila(*["---"] * 4)]
    for estrategia, r in resultados.items():
        fallos = ", ".join(r["fallos"]) if r["fallos"] else "—"
        lineas.append(_fila(estrategia, format(r["hit@k"], ".3f"), format(r["mrr"], ".3f"), fallos))
    return "\n".join(lineas)


if __name__ == "__main__":
    from comun.documentos import cargar_trozos
    from s06_ej2_busqueda import BuscadorBM25, BuscadorHibrido, BuscadorSemantico

    trozos = cargar_trozos()
    lexico = BuscadorBM25(trozos)
    semantico = BuscadorSemantico(trozos)
    estrategias = {
        "BM25": lexico.buscar,
        "Semántica": semantico.buscar,
        "Híbrida (RRF)": BuscadorHibrido(lexico, semantico).buscar,
    }
    preguntas = cargar_preguntas()
    print(f"Preguntas con fuente: {len(preguntas)}")
    for k in (1, 3):
        resultados = {nombre: evaluar(buscar, preguntas, k) for nombre, buscar in estrategias.items()}
        print(f"\nk = {k}\n{tabla(resultados, k)}")
