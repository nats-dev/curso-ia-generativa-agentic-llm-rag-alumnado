"""Sesión 1 - Ejercicio 1: clasificar casos de uso por paradigma."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

RUTA_CASOS = Path(__file__).resolve().parents[2] / "datos" / "atlantica" / "casos_uso.json"

PARADIGMAS = (
    "reglas_optimizacion",
    "ml_supervisado",
    "ml_no_supervisado",
    "deep_learning_vision",
    "ia_generativa",
    "agente",
)


def cargar_casos(ruta: Path = RUTA_CASOS) -> list[dict]:
    """Devuelve la lista de casos de uso del fichero JSON."""
    with Path(ruta).open(encoding="utf-8") as fichero:
        datos = json.load(fichero)

    if isinstance(datos, list):
        return datos
    if isinstance(datos, dict) and isinstance(datos.get("casos"), list):
        return datos["casos"]
    raise ValueError("Formato de JSON no reconocido: se esperaba una lista o un dict con 'casos'.")


def clasificacion_manual() -> dict[str, dict]:
    """Tu clasificación de los 8 casos de ``casos_uso.json``.

    Devuelve un diccionario ``{id_caso: {"paradigma", "tipo_modelo", "justificacion"}}``.
    ``paradigma`` debe ser uno de ``PARADIGMAS``.
    """
    # TODO: completa el diccionario con los 8 casos (C1 a C8)
    return {
        "C1": {
            "paradigma": "ml_supervisado",
            "tipo_modelo": "regresión o clasificación supervisada",
            "justificacion": "Predice una variable objetivo a partir de datos históricos etiquetados.",
        },
        "C2": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM / modelo generativo de texto",
            "justificacion": "Genera nuevo contenido textual o resúmenes a partir de instrucciones.",
        },
        "C3": {
            "paradigma": "deep_learning_vision",
            "tipo_modelo": "CNN / modelo de visión por computador",
            "justificacion": "Analiza imágenes para detectar patrones o defectos visuales.",
        },
        "C4": {
            "paradigma": "reglas_optimizacion",
            "tipo_modelo": "programación matemática / motor de reglas",
            "justificacion": "Resuelve asignaciones o rutas sujetas a restricciones explícitas y objetivos.",
        },
        "C5": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "modelo generativo multimodal o de lenguaje",
            "justificacion": "Produce respuestas o borradores adaptados al contexto solicitado.",
        },
        "C6": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "detección de anomalías / clustering",
            "justificacion": "Identifica comportamientos atípicos o agrupaciones sin etiquetas previas.",
        },
        "C7": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "segmentación por clustering",
            "justificacion": "Agrupa registros similares según sus características sin etiqueta previa.",
        },
        "C8": {
            "paradigma": "agente",
            "tipo_modelo": "agente autónomo con herramientas",
            "justificacion": "Planifica pasos, invoca herramientas y verifica resultados hacia un objetivo.",
        },
    }


def validar_ficha(ficha: dict[str, dict], casos: list[dict] | None = None) -> list[str]:
    """Devuelve la lista de problemas de la ficha (vacía si es correcta).

    Comprueba que están todos los casos, que el paradigma es válido, que hay tipo
    de modelo y que la justificación tiene al menos 20 caracteres.
    """
    problemas: list[str] = []

    if casos:
        for caso in casos:
            caso_id = caso["id"]
            if caso_id not in ficha:
                problemas.append(f"{caso_id}: falta la clasificación en la ficha.")

    for caso_id, datos in ficha.items():
        paradigma = datos.get("paradigma", "")
        if paradigma not in PARADIGMAS:
            problemas.append(f"{caso_id}: paradigma no válido ({paradigma!r}).")

        tipo_modelo = (datos.get("tipo_modelo") or "").strip()
        if not tipo_modelo:
            problemas.append(f"{caso_id}: falta indicar el tipo de modelo.")

        justificacion = (datos.get("justificacion") or "").strip()
        if len(justificacion) < 20:
            problemas.append(
                f"{caso_id}: la justificación es demasiado corta (mínimo 20 caracteres, tiene {len(justificacion)})."
            )

    return problemas


def resumen_por_paradigma(ficha: dict[str, dict]) -> dict[str, int]:
    """Cuenta cuántos casos hay de cada paradigma, en el orden de ``PARADIGMAS``."""
    conteo = Counter(
        entrada.get("paradigma")
        for entrada in ficha.values()
        if isinstance(entrada, dict) and entrada.get("paradigma") in PARADIGMAS
    )
    return {paradigma: conteo.get(paradigma, 0) for paradigma in PARADIGMAS}


def a_markdown(ficha: dict[str, dict], casos: list[dict]) -> str:
    """Devuelve la ficha como tabla Markdown: | Caso | Descripción | Paradigma | Tipo de modelo | Justificación |"""
    lineas = [
        "| Caso | Descripción | Paradigma | Tipo de modelo | Justificación |",
        "| --- | --- | --- | --- | --- |",
    ]
    for caso in casos:
        caso_id = caso["id"]
        descripcion = caso.get("caso") or caso.get("descripcion") or ""
        datos = ficha.get(caso_id, {})
        lineas.append(
            f"| {caso_id} | {descripcion} | {datos.get('paradigma', '')} | "
            f"{datos.get('tipo_modelo', '')} | {datos.get('justificacion', '')} |"
        )
    return "\n".join(lineas)


if __name__ == "__main__":
    casos = cargar_casos()
    ficha = clasificacion_manual()
    problemas = validar_ficha(ficha, casos)
    print("\n".join(problemas) if problemas else "Ficha completa y válida.\n")
    print(a_markdown(ficha, casos))
    print("\nResumen:", resumen_por_paradigma(ficha))
