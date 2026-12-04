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
    return json.loads(ruta.read_text(encoding="utf-8"))


def clasificacion_manual() -> dict[str, dict]:
    """Tu clasificación de los 8 casos de ``casos_uso.json``.

    Devuelve un diccionario ``{id_caso: {"paradigma", "tipo_modelo", "justificacion"}}``.
    ``paradigma`` debe ser uno de ``PARADIGMAS``.
    """
    return {
        "C1": {
            "paradigma": "ml_supervisado",
            "tipo_modelo": "Regresión / series temporales (p. ej. gradient boosting)",
            "justificacion": "Hay tres años de histórico con el valor real de camiones usados: "
                             "datos etiquetados para predecir una cantidad numérica.",
        },
        "C2": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM (generación de texto)",
            "justificacion": "La salida es un texto nuevo redactado a partir de la reclamación "
                             "y del historial; conviene revisión humana antes de enviar.",
        },
        "C3": {
            "paradigma": "deep_learning_vision",
            "tipo_modelo": "Red convolucional para detección + OCR",
            "justificacion": "La entrada son imágenes de cámara: localizar la matrícula y leer "
                             "sus caracteres es un problema clásico de visión.",
        },
        "C4": {
            "paradigma": "reglas_optimizacion",
            "tipo_modelo": "Solver de rutas (VRP con ventanas horarias)",
            "justificacion": "No se aprende de datos: es un problema de optimización combinatoria "
                             "con restricciones explícitas que un solver resuelve de forma exacta o heurística.",
        },
        "C5": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM con RAG sobre la política interna",
            "justificacion": "Responde en lenguaje natural recuperando los fragmentos de la política "
                             "y citándolos, lo que reduce alucinaciones.",
        },
        "C6": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "Detección de anomalías (Isolation Forest, autoencoder)",
            "justificacion": "El fraude es raro y casi no hay casos etiquetados: se modela lo normal "
                             "y se marcan las transacciones que se desvían para revisión.",
        },
        "C7": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "Clustering (k-means)",
            "justificacion": "No hay grupos predefinidos: se buscan segmentos de clientes a partir "
                             "de la similitud de sus patrones de envío.",
        },
        "C8": {
            "paradigma": "agente",
            "tipo_modelo": "LLM con herramientas (generar Terraform, validar política, abrir cambio)",
            "justificacion": "Encadena varios pasos y usa herramientas para actuar sobre sistemas, "
                             "con aprobación humana final antes de aplicar el cambio.",
        },
    }


def validar_ficha(ficha: dict[str, dict], casos: list[dict] | None = None) -> list[str]:
    """Devuelve la lista de problemas de la ficha (vacía si es correcta).

    Comprueba que están todos los casos, que el paradigma es válido, que hay tipo
    de modelo y que la justificación tiene al menos 20 caracteres.
    """
    if casos is None:
        casos = cargar_casos()
    problemas = []
    for caso in casos:
        id_caso = caso["id"]
        entrada = ficha.get(id_caso)
        if entrada is None:
            problemas.append(f"{id_caso}: falta la clasificación")
            continue
        if entrada.get("paradigma") not in PARADIGMAS:
            problemas.append(f"{id_caso}: paradigma no válido ({entrada.get('paradigma')!r})")
        if not str(entrada.get("tipo_modelo", "")).strip():
            problemas.append(f"{id_caso}: falta el tipo de modelo")
        if len(str(entrada.get("justificacion", "")).strip()) < 20:
            problemas.append(f"{id_caso}: la justificación es demasiado corta")
    return problemas


def resumen_por_paradigma(ficha: dict[str, dict]) -> dict[str, int]:
    """Cuenta cuántos casos hay de cada paradigma, en el orden de ``PARADIGMAS``."""
    cuenta = Counter(entrada["paradigma"] for entrada in ficha.values())
    return {p: cuenta.get(p, 0) for p in PARADIGMAS}


def a_markdown(ficha: dict[str, dict], casos: list[dict]) -> str:
    """Devuelve la ficha como tabla Markdown: | Caso | Descripción | Paradigma | Tipo de modelo | Justificación |"""
    lineas = [
        "| Caso | Descripción | Paradigma | Tipo de modelo | Justificación |",
        "| --- | --- | --- | --- | --- |",
    ]
    for caso in casos:
        entrada = ficha.get(caso["id"], {})
        celdas = [
            caso["id"],
            caso["caso"],
            entrada.get("paradigma", ""),
            entrada.get("tipo_modelo", ""),
            entrada.get("justificacion", ""),
        ]
        lineas.append("| " + " | ".join(str(c).replace("|", "\\|") for c in celdas) + " |")
    return "\n".join(lineas)


if __name__ == "__main__":
    casos = cargar_casos()
    ficha = clasificacion_manual()
    problemas = validar_ficha(ficha, casos)
    print("\n".join(problemas) if problemas else "Ficha completa y válida.\n")
    print(a_markdown(ficha, casos))
    print("\nResumen:", resumen_por_paradigma(ficha))
