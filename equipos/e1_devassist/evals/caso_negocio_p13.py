"""Práctica 13 · Caso de negocio de DevAssist (ejercicio 4 de la sesión 13 aplicado al reto).

Tres escenarios para el piloto, del más optimista al más prudente:

1. Tiempos del equipo (AS-IS/TO-BE de la sesión 11): 108 → 26 min por revisión.
2. Tiempos del informe docente de la práctica 11: 140 → 74 min por revisión.
3. Escenario 2 con la exactitud medida hoy en los casos de tarea: cuando DevAssist falla, la persona
   hace la revisión a mano y además pierde unos minutos leyendo la respuesta equivocada.

    python -m equipos.e1_devassist.evals.caso_negocio_p13
    python -m equipos.e1_devassist.evals.caso_negocio_p13 --revision revision_manual_gemma4_12b --salida caso_negocio_gemma4_12b
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

DIR_EQUIPO = Path(__file__).resolve().parents[1]
SALIDAS = DIR_EQUIPO / "salidas"
REVISION_MANUAL = DIR_EQUIPO / "evals" / "revision_manual_p13.json"
GOLDEN = DIR_EQUIPO / "evals" / "golden_set.jsonl"

# Supuestos del piloto (ver docs/canvas_caso_uso.md, «Supuestos más frágiles»)
PERSONAS_PILOTO = 10            # personas del equipo de Desarrollo de aplicaciones en el piloto
REVISIONES_PERSONA_MES = 6      # revisiones con pruebas por persona y mes
COSTE_HORA = 45.0               # €/h, coste interno de una persona desarrolladora
MINUTOS_PERDIDOS_SI_FALLA = 5   # leer y descartar una respuesta equivocada
COSTE_IMPLANTACION = 20_000.0   # integración con GitLab, índice RAG corporativo, evaluación y formación
COSTE_OPERACION_MES = 570.0     # 300 € de cuota de GPU en Faro-IA + 6 h/mes de mantenimiento y evaluación


@dataclass
class CasoNegocio:
    nombre: str
    horas_ahorradas_mes: float
    coste_hora: float
    coste_implantacion: float
    coste_operacion_mes: float
    riesgo: int          # 1 bajo · 5 alto
    madurez_datos: int   # 1 sin datos · 5 listos


def beneficio_mensual(c: CasoNegocio) -> float:
    return round(c.horas_ahorradas_mes * c.coste_hora - c.coste_operacion_mes, 2)


def meses_recuperacion(c: CasoNegocio) -> float:
    beneficio = beneficio_mensual(c)
    if beneficio <= 0:
        return math.inf
    return math.ceil(c.coste_implantacion / beneficio * 10) / 10


def roi_primer_anio(c: CasoNegocio) -> float:
    return round((12 * beneficio_mensual(c) - c.coste_implantacion) / c.coste_implantacion * 100, 1)


def recomendacion(c: CasoNegocio) -> str:
    meses = meses_recuperacion(c)
    if meses <= 12 and c.riesgo <= 3 and c.madurez_datos >= 3:
        return "Adelante"
    if meses <= 24 and c.madurez_datos >= 2:
        return "Piloto acotado"
    return "No recomendado"


def horas_ahorradas(minutos_por_revision: float, exactitud: float = 1.0) -> float:
    """Horas al mes: las revisiones correctas ahorran sus minutos; las fallidas cuestan ``MINUTOS_PERDIDOS_SI_FALLA``."""
    revisiones = PERSONAS_PILOTO * REVISIONES_PERSONA_MES
    minutos = revisiones * (exactitud * minutos_por_revision - (1 - exactitud) * MINUTOS_PERDIDOS_SI_FALLA)
    return round(minutos / 60, 1)


def escenarios(exactitud_tarea: float | None) -> list[CasoNegocio]:
    comun = {"coste_hora": COSTE_HORA, "coste_implantacion": COSTE_IMPLANTACION,
             "coste_operacion_mes": COSTE_OPERACION_MES, "riesgo": 2, "madurez_datos": 4}
    casos = [CasoNegocio("Equipo (108 → 26 min)", horas_ahorradas(108 - 26), **comun),
             CasoNegocio("Docente (140 → 74 min)", horas_ahorradas(140 - 74), **comun)]
    if exactitud_tarea is not None:
        casos.append(CasoNegocio(f"Docente con exactitud medida ({exactitud_tarea:.0%} en tarea)",
                                 horas_ahorradas(140 - 74, exactitud_tarea), **comun))
    return casos


def fila(c: CasoNegocio) -> dict:
    meses = meses_recuperacion(c)
    return {**asdict(c), "beneficio_mensual": beneficio_mensual(c),
            "meses_recuperacion": None if math.isinf(meses) else meses,
            "roi_primer_anio": roi_primer_anio(c), "recomendacion": recomendacion(c)}


def exactitud_tarea(ruta_manual: Path = REVISION_MANUAL, ruta_golden: Path = GOLDEN) -> float | None:
    """Fracción de casos de tarea con nota 2 en la revisión manual (el juez no está calibrado: ver plan de validación)."""
    if not ruta_manual.exists():
        return None
    notas = json.loads(ruta_manual.read_text(encoding="utf-8"))["notas"]
    tareas = [json.loads(l)["id"] for l in ruta_golden.read_text(encoding="utf-8").splitlines()
              if l.strip() and json.loads(l)["tipo"] == "tarea"]
    return sum(notas[i]["puntuacion"] == 2 for i in tareas) / len(tareas) if tareas else None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--revision", default=REVISION_MANUAL.stem, help="Revisión manual dentro de evals/ (sin .json)")
    parser.add_argument("--salida", default="caso_negocio_p13", help="Fichero de resultados dentro de salidas/ (sin .json)")
    args = parser.parse_args()
    exactitud = exactitud_tarea(DIR_EQUIPO / "evals" / f"{args.revision}.json")
    filas = [fila(c) for c in escenarios(exactitud)]
    print("| Escenario | Horas/mes | Beneficio €/mes | Recuperación | ROI año 1 | Recomendación |")
    print("| --- | --- | --- | --- | --- | --- |")
    for f in filas:
        meses = "nunca" if f["meses_recuperacion"] is None else f"{f['meses_recuperacion']} meses"
        print(f"| {f['nombre']} | {f['horas_ahorradas_mes']} | {f['beneficio_mensual']} | {meses} | "
              f"{f['roi_primer_anio']} % | {f['recomendacion']} |")
    SALIDAS.mkdir(exist_ok=True)
    supuestos = {"personas_piloto": PERSONAS_PILOTO, "revisiones_persona_mes": REVISIONES_PERSONA_MES,
                 "coste_hora": COSTE_HORA, "minutos_perdidos_si_falla": MINUTOS_PERDIDOS_SI_FALLA,
                 "coste_implantacion": COSTE_IMPLANTACION, "coste_operacion_mes": COSTE_OPERACION_MES}
    (SALIDAS / f"{args.salida}.json").write_text(json.dumps({"revision": args.revision, "supuestos": supuestos,
                                                              "escenarios": filas},
                                                              ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
