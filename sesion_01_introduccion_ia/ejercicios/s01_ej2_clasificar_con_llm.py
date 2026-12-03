"""Sesión 1 - Ejercicio 2: pedir la clasificación a un LLM y compararla con la tuya."""

from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

PARADIGMAS = (
    "reglas_optimizacion",
    "ml_supervisado",
    "ml_no_supervisado",
    "deep_learning_vision",
    "ia_generativa",
    "agente",
)


class Clasificacion(BaseModel):
    """Salida estructurada que debe devolver el modelo."""

    paradigma: Literal[
        "reglas_optimizacion",
        "ml_supervisado",
        "ml_no_supervisado",
        "deep_learning_vision",
        "ia_generativa",
        "agente",
    ]
    tipo_modelo: str
    justificacion: str


SISTEMA = (
    "Eres un consultor experto en inteligencia artificial aplicada a empresas. "
    "Clasificas casos de uso según el paradigma técnico más adecuado y justificas en una frase."
)


def _invocar_llm(prompt: str) -> str:
    """Llama a ``comun.llm.chat`` pasando el prompt de sistema si lo acepta."""
    params = inspect.signature(llm.chat).parameters
    for clave in ("sistema", "system", "system_prompt", "instrucciones"):
        if clave in params:
            return llm.chat(prompt, **{clave: SISTEMA})
    return llm.chat(prompt)


def construir_prompt(caso: str) -> str:
    """Construye el mensaje para el modelo.

    Debe incluir el caso, la lista de paradigmas posibles (los de ``PARADIGMAS``)
    y pedir una respuesta en JSON con los campos paradigma, tipo_modelo y justificacion.
    """
    lista_paradigmas = "\n".join(f"- {p}" for p in PARADIGMAS)
    return (
        "Clasifica el siguiente caso de uso empresarial en exactamente uno de los "
        "paradigmas permitidos.\n\n"
        f"Paradigmas posibles:\n{lista_paradigmas}\n\n"
        f"Caso de uso:\n{caso}\n\n"
        "Responde únicamente con un objeto JSON válido (sin texto adicional) "
        "con los siguientes campos:\n"
        "{\n"
        '  "paradigma": "<uno de los paradigmas posibles>",\n'
        '  "tipo_modelo": "<algoritmo, arquitectura o enfoque concreto>",\n'
        '  "justificacion": "<justificación breve en una frase>"\n'
        "}"
    )


def clasificar_con_llm(caso: str, max_reintentos: int = 3) -> Clasificacion:
    """Pide al modelo la clasificación de un caso y la devuelve validada."""
    prompt = construir_prompt(caso)
    ultimo_error: Exception | None = None

    for _ in range(max_reintentos):
        respuesta = _invocar_llm(prompt)
        try:
            if isinstance(respuesta, Clasificacion):
                return respuesta
            if isinstance(respuesta, dict):
                return Clasificacion.model_validate(respuesta)

            texto_limpio = re.sub(
                r"^```(?:json)?\s*|\s*```$", "", str(respuesta).strip()
            )
            return Clasificacion.model_validate_json(texto_limpio)
        except (ValidationError, ValueError) as exc:
            ultimo_error = exc

    raise ValueError(
        f"No se pudo obtener una clasificación válida tras {max_reintentos} intentos."
    ) from ultimo_error


def comparar(manual: dict[str, dict], automatica: dict[str, dict]) -> dict:
    """Compara dos fichas por paradigma.

    Devuelve ``{"coincidencias": int, "total": int, "porcentaje": float, "discrepancias": [ids]}``.
    El porcentaje va de 0 a 100 con un decimal. Solo cuentan los casos presentes en ambas.
    """
    comunes = [id_caso for id_caso in manual if id_caso in automatica]
    total = len(comunes)
    discrepancias = [
        id_caso
        for id_caso in comunes
        if manual[id_caso].get("paradigma") != automatica[id_caso].get("paradigma")
    ]
    coincidencias = total - len(discrepancias)
    porcentaje = round((coincidencias / total) * 100, 1) if total > 0 else 0.0

    return {
        "coincidencias": coincidencias,
        "total": total,
        "porcentaje": porcentaje,
        "discrepancias": discrepancias,
    }


def main() -> None:
    from s01_ej1_clasificacion import cargar_casos, clasificacion_manual

    casos = cargar_casos()
    automatica = {}
    for caso in casos:
        resultado = clasificar_con_llm(caso["caso"])
        automatica[caso["id"]] = resultado.model_dump()
        print(f"{caso['id']}: {resultado.paradigma:22} {resultado.tipo_modelo}")
    print("\nComparación con tu ficha:", comparar(clasificacion_manual(), automatica))


if __name__ == "__main__":
    main()