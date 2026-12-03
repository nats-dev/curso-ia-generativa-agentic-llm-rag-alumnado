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
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def clasificacion_manual() -> dict[str, dict]:
    """Tu clasificación de los 8 casos de ``casos_uso.json``.

    Devuelve un diccionario ``{id_caso: {"paradigma", "tipo_modelo", "justificacion"}}``.
    ``paradigma`` debe ser uno de ``PARADIGMAS``.
    """
    return {
        "C1": {
            "paradigma": "ml_supervisado",
            "tipo_modelo": "Regresión / series temporales (p. ej. gradient boosting)",
            "justificacion": "Hay tres años de histórico con la variable objetivo conocida (camiones necesarios): es predecir un valor numérico a partir de ejemplos etiquetados.",
        },
        "C2": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM (modelo de lenguaje generativo)",
            "justificacion": "Hay que producir texto nuevo y personalizado a partir del texto de la reclamación y del historial: es generación de lenguaje natural.",
        },
        "C3": {
            "paradigma": "deep_learning_vision",
            "tipo_modelo": "Red convolucional para detección + OCR de matrículas",
            "justificacion": "La entrada son imágenes de cámara; localizar y leer caracteres en imágenes es una tarea clásica de visión por computador con deep learning.",
        },
        "C4": {
            "paradigma": "reglas_optimizacion",
            "tipo_modelo": "Solver de optimización (VRP con ventanas horarias, p. ej. OR-Tools)",
            "justificacion": "Es un problema de rutas con restricciones explícitas y un objetivo bien definido; se resuelve con optimización combinatoria, no hace falta aprender de datos.",
        },
        "C5": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM con RAG sobre la política interna",
            "justificacion": "Responde preguntas en lenguaje natural citando documentos internos: recuperar los fragmentos relevantes y generar la respuesta con un LLM.",
        },
        "C6": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "Detección de anomalías (Isolation Forest, autoencoder)",
            "justificacion": "El fraude es raro y casi nunca está etiquetado; se buscan transacciones que se desvían del patrón normal, típico de detección de anomalías no supervisada.",
        },
        "C7": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "Clustering (k-means, DBSCAN)",
            "justificacion": "No hay grupos predefinidos: se trata de descubrir segmentos de clientes según su patrón de envíos, que es agrupamiento no supervisado.",
        },
        "C8": {
            "paradigma": "agente",
            "tipo_modelo": "Agente basado en LLM con herramientas (Terraform, validador de políticas, sistema de cambios)",
            "justificacion": "Encadena varios pasos y usa herramientas (generar, validar, abrir la solicitud) con una persona aprobando al final: es un flujo agéntico.",
        },
    }


def validar_ficha(ficha: dict[str, dict], casos: list[dict] | None = None) -> list[str]:
    """Devuelve la lista de problemas de la ficha (vacía si es correcta).

    Comprueba que están todos los casos, que el paradigma es válido, que hay tipo
    de modelo y que la justificación tiene al menos 20 caracteres.
    """
    if casos is None:
        casos = cargar_casos()
    problemas: list[str] = []
    for caso in casos:
        id_caso = caso["id"]
        if id_caso not in ficha:
            problemas.append(f"{id_caso}: falta la clasificación")
            continue
        entrada = ficha[id_caso]
        if entrada.get("paradigma") not in PARADIGMAS:
            problemas.append(f"{id_caso}: paradigma no válido ({entrada.get('paradigma')!r})")
        if not str(entrada.get("tipo_modelo", "")).strip():
            problemas.append(f"{id_caso}: falta el tipo de modelo")
        if len(str(entrada.get("justificacion", "")).strip()) < 20:
            problemas.append(f"{id_caso}: justificación demasiado corta (mínimo 20 caracteres)")
    return problemas


def resumen_por_paradigma(ficha: dict[str, dict]) -> dict[str, int]:
    """Cuenta cuántos casos hay de cada paradigma, en el orden de ``PARADIGMAS``."""
    conteo = Counter(entrada.get("paradigma") for entrada in ficha.values())
    return {paradigma: conteo.get(paradigma, 0) for paradigma in PARADIGMAS}


def a_markdown(ficha: dict[str, dict], casos: list[dict]) -> str:
    """Devuelve la ficha como tabla Markdown: | Caso | Descripción | Paradigma | Tipo de modelo | Justificación |"""
    def celda(texto: str) -> str:
        return str(texto).replace("|", "\\|").replace("\n", " ")

    lineas = [
        "| Caso | Descripción | Paradigma | Tipo de modelo | Justificación |",
        "| --- | --- | --- | --- | --- |",
    ]
    for caso in casos:
        entrada = ficha.get(caso["id"], {})
        lineas.append(
            f"| {caso['id']} | {celda(caso['caso'])} | {celda(entrada.get('paradigma', ''))} "
            f"| {celda(entrada.get('tipo_modelo', ''))} | {celda(entrada.get('justificacion', ''))} |"
        )
    return "\n".join(lineas)


if __name__ == "__main__":
    casos = cargar_casos()
    ficha = clasificacion_manual()
    problemas = validar_ficha(ficha, casos)
    print("\n".join(problemas) if problemas else "Ficha completa y válida.\n")
    print(a_markdown(ficha, casos))
    print("\nResumen:", resumen_por_paradigma(ficha))
