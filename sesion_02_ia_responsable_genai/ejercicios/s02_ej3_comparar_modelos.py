"""Sesión 2 - Ejercicio 3: comparar modelos con la misma pregunta.

Ejecuta con el modelo real (tarda unos minutos):
    python sesion_02_ia_responsable_genai/ejercicios/s02_ej3_comparar_modelos.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

MODELOS = ["granite4:micro", "gemma3:4b", "qwen3:4b"]
PREGUNTAS = [
    "Resume en una frase qué es la gestión de cambios en TI.",
    "¿Cuánto es 17 × 23? Responde solo con el número.",
    "Escribe una función Python que devuelva True si un número es primo.",
]


def ejecutar_en_modelo(pregunta: str, modelo: str) -> dict:
    """Llama al modelo y devuelve un diccionario con:
    ``modelo``, ``respuesta``, ``segundos``, ``tokens_salida`` y ``tokens_por_segundo`` (redondeado a 1 decimal).

    Usa ``llm.chat(..., modelo=modelo, temperatura=0)`` y lee las métricas de ``llm.ultima_llamada``.
    """
    mensajes = [{"role": "user", "content": pregunta}]
    respuesta = llm.chat(mensajes, modelo=modelo, temperatura=0)

    info = getattr(llm, "ultima_llamada", None)

    def _leer(claves: tuple[str, ...], defecto: float | int) -> float | int:
        if info is None:
            return defecto
        if isinstance(info, dict):
            for k in claves:
                if k in info and info[k] is not None:
                    return info[k]
        for k in claves:
            val = getattr(info, k, None)
            if val is not None:
                return val
        return defecto

    segundos = float(_leer(("segundos", "duracion", "tiempo", "elapsed"), 0.0) or 0.0)
    tokens_salida = int(_leer(("tokens_salida", "tokens", "eval_count", "output_tokens"), 0) or 0)
    tps = round(tokens_salida / segundos, 1) if segundos > 0 else 0.0

    return {
        "modelo": modelo,
        "respuesta": respuesta,
        "segundos": segundos,
        "tokens_salida": tokens_salida,
        "tokens_por_segundo": tps,
    }


def comparar_modelos(pregunta: str, modelos: list[str]) -> list[dict]:
    """Ejecuta la pregunta en cada modelo. Si un modelo falla, su ``respuesta`` empieza por ``ERROR:``
    y los números valen 0 (la comparación continúa con los demás)."""
    resultados: list[dict] = []
    for modelo in modelos:
        try:
            resultados.append(ejecutar_en_modelo(pregunta, modelo))
        except Exception as exc:
            resultados.append(
                {
                    "modelo": modelo,
                    "respuesta": f"ERROR: {exc}",
                    "segundos": 0,
                    "tokens_salida": 0,
                    "tokens_por_segundo": 0,
                }
            )
    return resultados


def tabla_markdown(resultados: list[dict], ancho: int = 60) -> str:
    """Tabla: | Modelo | Segundos | Tokens | Tokens/s | Respuesta |
    Segundos con 1 decimal. La respuesta se recorta a ``ancho`` caracteres, sin saltos de línea
    (sustituidos por espacios) y añadiendo «…» si se ha recortado."""
    lineas = [
        "| Modelo | Segundos | Tokens | Tokens/s | Respuesta |",
        "| --- | --- | --- | --- | --- |",
    ]

    for fila in resultados:
        modelo = str(fila.get("modelo", "")).replace("|", "\\|")
        segundos = f"{float(fila.get('segundos', 0.0)):.1f}"
        tokens = fila.get("tokens_salida", 0)
        tps = f"{float(fila.get('tokens_por_segundo', 0.0)):.1f}"

        texto = " ".join(str(fila.get("respuesta", "")).splitlines()).strip()
        if len(texto) > ancho:
            texto = texto[:ancho] + "…"
        texto = texto.replace("|", "\\|")

        lineas.append(f"| {modelo} | {segundos} | {tokens} | {tps} | {texto} |")

    return "\n".join(lineas)


if __name__ == "__main__":
    disponibles = llm.modelos_disponibles()
    modelos = [m for m in MODELOS if any(d.startswith(m) for d in disponibles)]
    for pregunta in PREGUNTAS:
        print(f"\n### {pregunta}\n")
        print(tabla_markdown(comparar_modelos(pregunta, modelos)))
