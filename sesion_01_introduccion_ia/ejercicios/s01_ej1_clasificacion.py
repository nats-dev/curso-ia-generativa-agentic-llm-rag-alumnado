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
    with ruta.open("r", encoding="utf-8") as fichero:
        datos = json.load(fichero)
    if isinstance(datos, dict) and "casos" in datos:
        return datos["casos"]
    return datos


def clasificacion_manual() -> dict[str, dict]:
    """Tu clasificación de los 8 casos de ``casos_uso.json``.

    Devuelve un diccionario ``{id_caso: {"paradigma", "tipo_modelo", "justificacion"}}``.
    ``paradigma`` debe ser uno de ``PARADIGMAS``.
    """
    return {
        "C1": {
            "paradigma": "ml_supervisado",
            "tipo_modelo": "Regresión / Gradient Boosting (XGBoost)",
            "justificacion": "Se cuenta con histórico de datos etiquetados para predecir una variable objetivo futura.",
        },
        "C2": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM (Large Language Model)",
            "justificacion": "Requiere comprender y redactar texto en lenguaje natural adaptado al contexto de la consulta.",
        },
        "C3": {
            "paradigma": "deep_learning_vision",
            "tipo_modelo": "CNN / Visión artificial (YOLO / ResNet)",
            "justificacion": "El caso exige analizar imágenes o vídeo para detectar defectos o elementos visuales.",
        },
        "C4": {
            "paradigma": "reglas_optimizacion",
            "tipo_modelo": "Programación lineal / Motor de reglas deterministas",
            "justificacion": "Existen restricciones operativas explícitas y una función objetivo matemática que optimizar.",
        },
        "C5": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM con recuperación de contexto (RAG)",
            "justificacion": "Necesita resumir, transformar o generar contenido textual a partir de documentos empresariales.",
        },
        "C6": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "Clustering (K-Means / DBSCAN)",
            "justificacion": "Agrupa entidades o clientes por similitud de comportamiento sin disponer de etiquetas previas.",
        },
        "C7": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "Detección de anomalías (Isolation Forest)",
            "justificacion": "Identifica patrones atípicos o desviaciones respecto al comportamiento habitual sin etiquetas.",
        },
        "C8": {
            "paradigma": "agente",
            "tipo_modelo": "Agente basado en LLM con uso de herramientas",
            "justificacion": "Planifica pasos de forma autónoma e invoca herramientas externas para completar una tarea.",
        },
    }


def validar_ficha(ficha: dict[str, dict], casos: list[dict] | None = None) -> list[str]:
    """Devuelve la lista de problemas de la ficha (vacía si es correcta).

    Comprueba que están todos los casos, que el paradigma es válido, que hay tipo
    de modelo y que la justificación tiene al menos 20 caracteres.
    """
    problemas: list[str] = []

    ids_esperados = (
        [caso["id"] for caso in casos]
        if casos is not None
        else [f"C{i}" for i in range(1, 9)]
    )

    for id_caso in ids_esperados:
        if id_caso not in ficha:
            problemas.append(f"{id_caso}: falta la clasificación.")

    for id_caso in ficha:
        if id_caso not in ids_esperados:
            problemas.append(f"{id_caso}: no pertenece a la lista de casos esperada.")

    for id_caso, entrada in ficha.items():
        if not isinstance(entrada, dict):
            problemas.append(f"{id_caso}: la entrada debe ser un diccionario.")
            continue

        paradigma = entrada.get("paradigma")
        if paradigma not in PARADIGMAS:
            problemas.append(f"{id_caso}: paradigma no válido ({paradigma!r}).")

        tipo_modelo = entrada.get("tipo_modelo")
        if not isinstance(tipo_modelo, str) or not tipo_modelo.strip():
            problemas.append(f"{id_caso}: falta indicar el tipo de modelo.")

        justificacion = entrada.get("justificacion")
        if not isinstance(justificacion, str) or len(justificacion.strip()) < 20:
            problemas.append(
                f"{id_caso}: la justificación es demasiado corta (debe tener al menos 20 caracteres)."
            )

    return problemas


def resumen_por_paradigma(ficha: dict[str, dict]) -> dict[str, int]:
    """Cuenta cuántos casos hay de cada paradigma, en el orden de ``PARADIGMAS``."""
    conteo = Counter(
        entrada.get("paradigma")
        for entrada in ficha.values()
        if isinstance(entrada, dict)
    )
    return {paradigma: conteo[paradigma] for paradigma in PARADIGMAS}


def a_markdown(ficha: dict[str, dict], casos: list[dict]) -> str:
    """Devuelve la ficha como tabla Markdown: | Caso | Descripción | Paradigma | Tipo de modelo | Justificación |"""
    lineas = [
        "| Caso | Descripción | Paradigma | Tipo de modelo | Justificación |",
        "| --- | --- | --- | --- | --- |",
    ]

    for caso in casos:
        id_caso = str(caso.get("id", ""))
        descripcion = str(
            caso.get("caso")
            or caso.get("descripcion")
            or caso.get("titulo")
            or ""
        )
        entrada = ficha.get(id_caso, {})
        paradigma = str(entrada.get("paradigma", ""))
        tipo_modelo = str(entrada.get("tipo_modelo", ""))
        justificacion = str(entrada.get("justificacion", ""))

        celdas = [
            valor.replace("|", "\\|").replace("\n", " ").strip()
            for valor in (id_caso, descripcion, paradigma, tipo_modelo, justificacion)
        ]
        lineas.append(f"| {' | '.join(celdas)} |")

    return "\n".join(lineas)


if __name__ == "__main__":
    casos = cargar_casos()
    ficha = clasificacion_manual()
    problemas = validar_ficha(ficha, casos)
    print("\n".join(problemas) if problemas else "Ficha completa y válida.\n")
    print(a_markdown(ficha, casos))
    print("\nResumen:", resumen_por_paradigma(ficha))