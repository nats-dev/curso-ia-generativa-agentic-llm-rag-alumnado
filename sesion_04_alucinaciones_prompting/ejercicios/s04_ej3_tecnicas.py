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
    texto_min = texto.lower()
    coincidencias = [
        (texto_min.find(categoria.lower()), categoria)
        for categoria in CATEGORIAS
        if categoria.lower() in texto_min
    ]
    return min(coincidencias)[1] if coincidencias else None


def zero_shot(incidencia: str) -> str | None:
    """Clasifica la incidencia sin ejemplos, con temperatura 0. Devuelve la categoría normalizada."""
    sistema = (
        "Clasifica la incidencia en una de estas categorías: transporte, almacén, sistemas. "
        "Responde solamente con el nombre de la categoría."
    )
    respuesta = llm.chat(incidencia, sistema=sistema, temperatura=0)
    return normalizar_categoria(respuesta)


def mensajes_few_shot(incidencia: str) -> list[dict]:
    """Mensajes: uno de sistema con la instrucción y las categorías, un par user/assistant por
    cada ejemplo de ``EJEMPLOS`` y, al final, la incidencia como mensaje user."""
    mensajes = [{
        "role": "system",
        "content": (
            "Clasifica cada incidencia en una de estas categorías: "
            "transporte, almacén, sistemas. Responde solamente con la categoría."
        ),
    }]

    for ejemplo_incidencia, categoria in EJEMPLOS:
        mensajes.append({"role": "user", "content": ejemplo_incidencia})
        mensajes.append({"role": "assistant", "content": categoria})

    mensajes.append({"role": "user", "content": incidencia})
    return mensajes


def few_shot(incidencia: str) -> str | None:
    """Clasifica con los mensajes few-shot y temperatura 0."""
    respuesta = llm.chat(mensajes_few_shot(incidencia), temperatura=0)
    return normalizar_categoria(respuesta)


def extraer_respuesta_final(texto: str) -> str:
    """Devuelve lo que va detrás de la ÚLTIMA aparición de «Respuesta final:» (sin distinguir
    mayúsculas), sin espacios en los extremos. Si no aparece, devuelve la última línea no vacía."""
    coincidencias = list(re.finditer(r"respuesta\s+final\s*:", texto, re.IGNORECASE))
    if coincidencias:
        return texto[coincidencias[-1].end():].strip()

    lineas_no_vacias = [linea.strip() for linea in texto.splitlines() if linea.strip()]
    return lineas_no_vacias[-1] if lineas_no_vacias else ""


def con_razonamiento(pregunta: str) -> tuple[str, str]:
    """Pide razonar paso a paso y terminar con «Respuesta final: …». Devuelve ``(texto_completo, respuesta_final)``."""
    sistema = (
        "Responde en español. Razona el problema paso a paso y termina obligatoriamente "
        "con una línea «Respuesta final: » seguida del resultado."
    )
    texto_completo = llm.chat(pregunta, sistema=sistema, temperatura=0)
    return texto_completo, extraer_respuesta_final(texto_completo)


if __name__ == "__main__":
    for incidencia in ["La carretilla del pasillo 3 no arranca", "El portal da error 500 al descargar albaranes",
                       "Retraso en Burgos por un pinchazo"]:
        print(f"{incidencia[:45]:46} zero-shot={zero_shot(incidencia)}  few-shot={few_shot(incidencia)}")
    pregunta = ("Un envío en rígido recorre 120 km con 1.500 kg. El precio es 0,95 €/km más 0,02 € por kg por encima "
                "de 1.000 kg y por cada 100 km. ¿Cuál es el precio base antes de recargos?")
    _, respuesta = con_razonamiento(pregunta)
    print("\nCon razonamiento:", respuesta, "(correcto: 126 €)")
