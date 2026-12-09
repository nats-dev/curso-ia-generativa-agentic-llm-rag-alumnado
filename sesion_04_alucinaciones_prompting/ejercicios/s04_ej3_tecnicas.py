"""Sesión 4 - Ejercicio 3: zero-shot, few-shot y cadena de pensamiento.

    python sesion_04_alucinaciones_prompting/ejercicios/s04_ej3_tecnicas.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

CATEGORIAS = ["transporte", "almacén", "sistemas"]
EJEMPLOS = [
    ("El camión 4312 lleva dos horas parado en la AP-9", "transporte"),
    ("Faltan 12 palés en la ubicación B-14", "almacén"),
    ("Faro no carga la lista de envíos", "sistemas"),
]


def normalizar_categoria(texto: str) -> str | None:
    """Categoría de ``CATEGORIAS`` que aparece antes en el texto (la de menor posición, sin
    distinguir mayúsculas), o None si no aparece ninguna. No es la primera de la lista: en
    «transporte o sistemas» devuelve "transporte"."""
    texto_lower = texto.lower()
    mejor_pos: int | None = None
    mejor_cat: str | None = None

    for cat in CATEGORIAS:
        pos = texto_lower.find(cat.lower())
        if pos != -1 and (mejor_pos is None or pos < mejor_pos):
            mejor_pos = pos
            mejor_cat = cat

    return mejor_cat


def zero_shot(incidencia: str) -> str | None:
    """Clasifica la incidencia sin ejemplos, con temperatura 0. Devuelve la categoría normalizada."""
    cats_str = ", ".join(CATEGORIAS)
    prompt = (
        f"Clasifica la siguiente incidencia en una de estas categorías: {cats_str}.\n"
        f"Responde únicamente con el nombre de la categoría.\n\n"
        f"Incidencia: {incidencia}"
    )
    respuesta = llm.chat(prompt, temperatura=0)
    texto = respuesta if isinstance(respuesta, str) else str(respuesta)
    return normalizar_categoria(texto)


def mensajes_few_shot(incidencia: str) -> list[dict]:
    """Mensajes: uno de sistema con la instrucción y las categorías, un par user/assistant por
    cada ejemplo de ``EJEMPLOS`` y, al final, la incidencia como mensaje user."""
    cats_str = ", ".join(CATEGORIAS)
    mensajes: list[dict] = [
        {
            "role": "system",
            "content": (
                f"Clasifica incidencias logísticas en una categoría exacta: {cats_str}. "
                "Responde solo con el nombre de la categoría."
            ),
        }
    ]
    for ejemplo_incidencia, ejemplo_cat in EJEMPLOS:
        mensajes.append({"role": "user", "content": ejemplo_incidencia})
        mensajes.append({"role": "assistant", "content": ejemplo_cat})
    mensajes.append({"role": "user", "content": incidencia})
    return mensajes


def few_shot(incidencia: str) -> str | None:
    """Clasifica con los mensajes few-shot y temperatura 0."""
    respuesta = llm.chat(mensajes_few_shot(incidencia), temperatura=0)
    texto = respuesta if isinstance(respuesta, str) else str(respuesta)
    return normalizar_categoria(texto)


def extraer_respuesta_final(texto: str) -> str:
    """Devuelve lo que va detrás de la ÚLTIMA aparición de «Respuesta final:» (sin distinguir
    mayúsculas), sin espacios en los extremos. Si no aparece, devuelve la última línea no vacía."""
    matches = list(re.finditer(r"respuesta final:", texto, flags=re.IGNORECASE))
    if matches:
        ultimo = matches[-1]
        return texto[ultimo.end():].strip()

    for linea in reversed(texto.splitlines()):
        limpia = linea.strip()
        if limpia:
            return limpia
    return ""


def con_razonamiento(pregunta: str) -> tuple[str, str]:
    """Pide razonar paso a paso y terminar con «Respuesta final: …». Devuelve ``(texto_completo, respuesta_final)``."""
    prompt = (
        f"{pregunta}\n\n"
        "Razona paso a paso y en la última línea escribe exactamente: Respuesta final: <resultado>"
    )
    respuesta = llm.chat(prompt, temperatura=0)
    texto_completo = respuesta if isinstance(respuesta, str) else str(respuesta)
    return texto_completo, extraer_respuesta_final(texto_completo)


if __name__ == "__main__":
    for incidencia in ["La carretilla del pasillo 3 no arranca", "El portal da error 500 al descargar albaranes",
                       "Retraso en Burgos por un pinchazo"]:
        print(f"{incidencia[:45]:46} zero-shot={zero_shot(incidencia)}  few-shot={few_shot(incidencia)}")
    pregunta = ("Un envío en rígido recorre 120 km con 1.500 kg. El precio es 0,95 €/km más 0,02 € por kg por encima "
                "de 1.000 kg y por cada 100 km. ¿Cuál es el precio base antes de recargos?")
    _, respuesta = con_razonamiento(pregunta)
    print("\nCon razonamiento:", respuesta, "(correcto: 126 €)")
