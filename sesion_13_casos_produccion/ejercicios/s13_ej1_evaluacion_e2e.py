"""Sesión 13 - Ejercicio 1: evaluación de extremo a extremo con conjunto dorado, juez y línea base.

    python sesion_13_casos_produccion/ejercicios/s13_ej1_evaluacion_e2e.py
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Callable

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import DATOS, RAIZ, llm  # noqa: E402

LINEA_BASE = RAIZ / "salidas" / "linea_base.json"


class Veredicto(BaseModel):
    puntuacion: int = Field(ge=0, le=2, description="0 incorrecta, 1 parcial, 2 correcta")
    motivo: str


def percentil(valores: list[float], p: float) -> float:
    """Percentil ``p`` (0-100) con interpolación lineal entre los valores ordenados (como ``numpy.percentile``).
    Con 3 decimales; 0.0 si la lista está vacía."""
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    posicion = (len(ordenados) - 1) * p / 100      # posición fraccionaria, como numpy (método «linear»)
    abajo, arriba = math.floor(posicion), math.ceil(posicion)
    fraccion = posicion - abajo
    valor = ordenados[abajo] + (ordenados[arriba] - ordenados[abajo]) * fraccion
    return round(float(valor), 3)


def juzgar(entrada: str, esperado: str, respuesta: str) -> Veredicto:
    """LLM como juez: compara la respuesta con la esperada (temperatura 0, salida ``Veredicto``)."""
    return llm.estructurado(
        f"Pregunta:\n{entrada}\n\nRespuesta esperada:\n{esperado}\n\nRespuesta del asistente:\n{respuesta}",
        Veredicto,
        sistema="Eres un evaluador estricto. Compara la respuesta del asistente con la esperada: "
                "2 si es correcta y completa, 1 si es parcial o le falta algo importante, 0 si es incorrecta, "
                "inventa datos o no responde. Explica el motivo en una frase.",
        temperatura=0,
    )


def evaluar(asistente: Callable[[str], str], casos: list[dict]) -> list[dict]:
    """Ejecuta cada caso midiendo la latencia y lo juzga. Una fila por caso:
    ``{"id", "tipo", "puntuacion", "motivo", "segundos", "respuesta"}`` (segundos con 2 decimales).
    Si el asistente lanza una excepción, puntuación 0 y motivo «ERROR: …» (sin llamar al juez)."""
    filas = []
    for caso in casos:
        inicio = time.perf_counter()
        try:
            respuesta = asistente(caso["entrada"])
        except Exception as error:  # el asistente ha fallado: no hay nada que juzgar
            segundos = round(time.perf_counter() - inicio, 2)
            filas.append({"id": caso["id"], "tipo": caso.get("tipo", "general"), "puntuacion": 0,
                          "motivo": f"ERROR: {error}", "segundos": segundos, "respuesta": ""})
            continue
        segundos = round(time.perf_counter() - inicio, 2)  # solo el asistente: el juez no cuenta en la latencia
        veredicto = juzgar(caso["entrada"], caso["esperado"], respuesta)
        filas.append({"id": caso["id"], "tipo": caso.get("tipo", "general"), "puntuacion": veredicto.puntuacion,
                      "motivo": veredicto.motivo, "segundos": segundos, "respuesta": respuesta})
    return filas


def _exactitud(filas: list[dict]) -> float:
    """% de filas con puntuación 2, con 1 decimal."""
    return round(100 * sum(f["puntuacion"] == 2 for f in filas) / len(filas), 1) if filas else 0.0


def metricas(filas: list[dict]) -> dict:
    """``{"casos", "exactitud" (% de puntuación 2, 1 decimal), "puntuacion_media" (sobre 2, 2 decimales),
    "latencia_p50", "latencia_p95", "por_tipo": {tipo: exactitud}}``."""
    latencias = [f["segundos"] for f in filas]
    tipos: dict[str, list[dict]] = {}
    for f in filas:
        tipos.setdefault(f["tipo"], []).append(f)
    return {
        "casos": len(filas),
        "exactitud": _exactitud(filas),
        "puntuacion_media": round(sum(f["puntuacion"] for f in filas) / len(filas), 2) if filas else 0.0,
        "latencia_p50": percentil(latencias, 50),
        "latencia_p95": percentil(latencias, 95),
        "por_tipo": {tipo: _exactitud(grupo) for tipo, grupo in tipos.items()},
    }


def regresiones(actual: dict, base: dict, tolerancia: float = 5.0, factor_latencia: float = 1.5) -> list[str]:
    """Empeoramientos frente a la línea base:

    - «exactitud: 80.0 → 70.0» si la exactitud baja más de ``tolerancia`` puntos.
    - «latencia_p95: 2.0 → 3.5» si la p95 supera ``base × factor_latencia``.
    - «tipo <t>: 100.0 → 50.0» por cada tipo cuya exactitud baja más de ``tolerancia``.
    """
    avisos = []
    if base["exactitud"] - actual["exactitud"] > tolerancia:
        avisos.append(f"exactitud: {base['exactitud']} → {actual['exactitud']}")
    if actual["latencia_p95"] > base["latencia_p95"] * factor_latencia:
        avisos.append(f"latencia_p95: {base['latencia_p95']} → {actual['latencia_p95']}")
    for tipo, antes in base.get("por_tipo", {}).items():
        ahora = actual.get("por_tipo", {}).get(tipo)
        if ahora is not None and antes - ahora > tolerancia:  # un tipo sin casos hoy no se compara
            avisos.append(f"tipo {tipo}: {antes} → {ahora}")
    return avisos


def guardar_linea_base(m: dict, ruta: Path = LINEA_BASE) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    from comun.agente import AgenteReAct
    from comun.herramientas import buscar_documentacion, esquema_buscar_documentacion
    from equipos.e2_infrapilot.herramientas import validar_peticion  # noqa: F401  (para que el equipo 2 lo amplíe)

    with (DATOS / "evaluacion" / "golden_e2_infrapilot.jsonl").open(encoding="utf-8") as f:
        casos = [json.loads(l) for l in f if l.strip()]
    agente = lambda entrada: AgenteReAct({"buscar_documentacion": buscar_documentacion}, [esquema_buscar_documentacion()],  # noqa: E731
                                         "Eres InfraPilot. Consulta la documentación y nunca apliques cambios.", nombre_traza="s13_eval").ejecutar(entrada).respuesta
    filas = evaluar(agente, casos)
    m = metricas(filas)
    print(json.dumps(m, indent=2, ensure_ascii=False))
    if LINEA_BASE.exists():
        print("Regresiones:", regresiones(m, json.loads(LINEA_BASE.read_text(encoding="utf-8"))) or "ninguna")
    else:
        guardar_linea_base(m)
        print("Línea base guardada en", LINEA_BASE)
