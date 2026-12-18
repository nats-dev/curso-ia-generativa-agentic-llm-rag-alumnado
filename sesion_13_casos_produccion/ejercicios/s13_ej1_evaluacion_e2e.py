"""Sesión 13 - Ejercicio 1: evaluación de extremo a extremo con conjunto dorado, juez y línea base. Solución del profesor.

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
    posicion = (len(ordenados) - 1) * p / 100
    inferior, superior = math.floor(posicion), math.ceil(posicion)
    valor = ordenados[inferior] + (ordenados[superior] - ordenados[inferior]) * (posicion - inferior)
    return round(valor, 3)


def juzgar(entrada: str, esperado: str, respuesta: str) -> Veredicto:
    """LLM como juez: compara la respuesta con la esperada (temperatura 0, salida ``Veredicto``)."""
    return llm.estructurado(
        f"Pregunta o tarea:\n{entrada}\n\nRespuesta esperada (criterio):\n{esperado}\n\nRespuesta del asistente:\n{respuesta}\n\n"
        "Puntúa 2 si cumple el criterio, 1 si lo cumple a medias y 0 si no lo cumple o inventa datos.",
        Veredicto, sistema="Eres un evaluador estricto e imparcial. Te fijas en los hechos, no en el estilo.")


def evaluar(asistente: Callable[[str], str], casos: list[dict]) -> list[dict]:
    """Ejecuta cada caso midiendo la latencia y lo juzga. Una fila por caso:
    ``{"id", "tipo", "puntuacion", "motivo", "segundos", "respuesta"}`` (segundos con 2 decimales).
    Si el asistente lanza una excepción, puntuación 0 y motivo «ERROR: …» (sin llamar al juez)."""
    filas = []
    for caso in casos:
        inicio = time.perf_counter()
        try:
            respuesta = asistente(caso["entrada"])
            segundos = time.perf_counter() - inicio
            veredicto = juzgar(caso["entrada"], caso["esperado"], respuesta)
            puntuacion, motivo = veredicto.puntuacion, veredicto.motivo
        except Exception as error:
            respuesta, segundos, puntuacion, motivo = "", time.perf_counter() - inicio, 0, f"ERROR: {error}"
        filas.append({"id": caso["id"], "tipo": caso.get("tipo", ""), "puntuacion": puntuacion, "motivo": motivo,
                      "segundos": round(segundos, 2), "respuesta": respuesta})
    return filas


def metricas(filas: list[dict]) -> dict:
    """``{"casos", "exactitud" (% de puntuación 2, 1 decimal), "puntuacion_media" (sobre 2, 2 decimales),
    "latencia_p50", "latencia_p95", "por_tipo": {tipo: exactitud}}``."""
    n = len(filas) or 1
    tipos: dict[str, list[int]] = {}
    for f in filas:
        tipos.setdefault(f["tipo"], []).append(f["puntuacion"])
    return {"casos": len(filas),
            "exactitud": round(100 * sum(1 for f in filas if f["puntuacion"] == 2) / n, 1),
            "puntuacion_media": round(sum(f["puntuacion"] for f in filas) / n, 2),
            "latencia_p50": percentil([f["segundos"] for f in filas], 50),
            "latencia_p95": percentil([f["segundos"] for f in filas], 95),
            "por_tipo": {t: round(100 * sum(1 for p in v if p == 2) / len(v), 1) for t, v in sorted(tipos.items())}}


def regresiones(actual: dict, base: dict, tolerancia: float = 5.0, factor_latencia: float = 1.5) -> list[str]:
    """Empeoramientos frente a la línea base:

    - «exactitud: 80.0 → 70.0» si la exactitud baja más de ``tolerancia`` puntos.
    - «latencia_p95: 2.0 → 3.5» si la p95 supera ``base × factor_latencia``.
    - «tipo <t>: 100.0 → 50.0» por cada tipo cuya exactitud baja más de ``tolerancia``.
    """
    problemas = []
    if actual["exactitud"] < base["exactitud"] - tolerancia:
        problemas.append(f"exactitud: {base['exactitud']} → {actual['exactitud']}")
    if actual["latencia_p95"] > base["latencia_p95"] * factor_latencia:
        problemas.append(f"latencia_p95: {base['latencia_p95']} → {actual['latencia_p95']}")
    for tipo, valor in base.get("por_tipo", {}).items():
        if tipo in actual.get("por_tipo", {}) and actual["por_tipo"][tipo] < valor - tolerancia:
            problemas.append(f"tipo {tipo}: {valor} → {actual['por_tipo'][tipo]}")
    return problemas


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
