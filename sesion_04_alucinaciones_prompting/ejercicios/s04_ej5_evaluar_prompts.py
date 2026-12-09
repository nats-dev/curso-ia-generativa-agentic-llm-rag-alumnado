"""Sesión 4 - Ejercicio 5: evaluar y comparar versiones de un prompt.

    python sesion_04_alucinaciones_prompting/ejercicios/s04_ej5_evaluar_prompts.py
"""

from __future__ import annotations

import json
import statistics
import sys
import unicodedata
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

PALABRAS_VACIAS = {"para", "como", "cada", "este", "esta", "estos", "estas", "debe", "pero", "porque", "según",
                   "sobre", "entre", "desde", "hasta", "también", "cuando", "donde", "solo", "sólo", "tiene",
                   "están", "están", "será", "sido", "hace", "otra", "otro", "antes", "después", "nunca"}


def cargar_golden(ruta: Path | str) -> list[dict]:
    """Lee un conjunto dorado en JSONL."""
    casos: list[dict] = []
    with Path(ruta).open(encoding="utf-8") as fh:
        for linea in fh:
            contenido = linea.strip()
            if contenido:
                casos.append(json.loads(contenido))
    return casos


def _normal(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def palabras_clave(texto: str) -> set[str]:
    """Palabras de más de 3 caracteres, en minúsculas y sin tildes, sin signos de puntuación
    en los extremos y que no estén en ``PALABRAS_VACIAS`` (comparadas también sin tildes)."""
    vacias_norm = {_normal(p) for p in PALABRAS_VACIAS}
    limpias: set[str] = set()

    for token in texto.split():
        palabra = _normal(token).strip(".,;:!?¿¡\"'()[]{}«»…-–—/\\")
        if len(palabra) > 3 and palabra.isalpha() and palabra not in vacias_norm:
            limpias.add(palabra)

    return limpias


def puntuar(respuesta: str, esperado: str) -> float:
    """Fracción de palabras clave del texto esperado que aparecen en la respuesta (2 decimales).
    Si el esperado no tiene palabras clave, 1.0."""
    claves_esperadas = palabras_clave(esperado)
    if not claves_esperadas:
        return 1.0

    claves_respuesta = palabras_clave(respuesta)
    texto_resp_norm = _normal(respuesta)
    aciertos = sum(
        1 for palabra in claves_esperadas
        if palabra in claves_respuesta or palabra in texto_resp_norm
    )
    return round(aciertos / len(claves_esperadas), 2)


def evaluar_version(nombre: str, responder: Callable[[str], str], casos: list[dict]) -> dict:
    """Ejecuta ``responder(caso["entrada"])`` en todos los casos y devuelve
    ``{"version": nombre, "media": media con 2 decimales, "por_caso": {id: puntuación}}``."""
    por_caso: dict[str, float] = {}
    puntuaciones: list[float] = []

    for caso in casos:
        caso_id = caso["id"]
        respuesta = responder(caso["entrada"])
        esperado = caso.get("esperado", caso.get("respuesta_esperada", ""))
        score = puntuar(respuesta, esperado)
        por_caso[caso_id] = score
        puntuaciones.append(score)

    media = round(statistics.mean(puntuaciones), 2) if puntuaciones else 0.0
    return {
        "version": nombre,
        "media": media,
        "por_caso": por_caso,
    }


def comparar(resultados: list[dict]) -> str:
    """Tabla Markdown | Versión | Media | ordenada de mejor a peor, y una última línea «Mejor: <versión>»."""
    ordenados = sorted(resultados, key=lambda r: r.get("media", 0.0), reverse=True)
    lineas = [
        "| Versión | Media |",
        "| --- | --- |",
    ]
    for item in ordenados:
        version = item.get("version", "")
        media = float(item.get("media", 0.0))
        lineas.append(f"| {version} | {media:.2f} |")

    mejor = ordenados[0].get("version", "") if ordenados else ""
    lineas.append(f"Mejor: {mejor}")
    return "\n".join(lineas)


if __name__ == "__main__":
    raiz = Path(__file__).resolve().parents[2]
    casos = cargar_golden(raiz / "datos" / "atlantica" / "evaluacion" / "golden_e2_infrapilot.jsonl")
    politica = (raiz / "datos" / "atlantica" / "documentos" / "06_politica_infraestructura_cloud.md").read_text(encoding="utf-8")
    v1 = lambda entrada: llm.chat(entrada, temperatura=0)  # noqa: E731
    v2 = lambda entrada: llm.chat(entrada, temperatura=0, sistema=(  # noqa: E731
        "Eres el asistente de infraestructura de Atlántica. Responde según esta política y cítala:\n" + politica))
    print(comparar([evaluar_version("v1 sin contexto", v1, casos), evaluar_version("v2 con política", v2, casos)]))
