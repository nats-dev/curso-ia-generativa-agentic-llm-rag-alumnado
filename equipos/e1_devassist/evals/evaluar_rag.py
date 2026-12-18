"""Evaluación de extremo a extremo del RAG de DevAssist y checklist de calidad (práctica 7).

Usa las métricas del ejercicio 2 de la sesión 7 (``evals/metricas_rag.py``) sobre
nuestro RAG: ``rag.busqueda.buscar`` (configuración ganadora de la sesión 6, índice
creado con ``rag.ingesta``) + un prompt de generación con citas ``[n]``.

Compara dos prompts de generación:

- ``referencia``: el prompt del RAG de referencia del curso (línea base).
- ``devassist``: nuestro prompt, que exige una cita por dato y da un ejemplo.

    python -m evals.evaluar_rag                    # los dos prompts
    python -m evals.evaluar_rag --prompt devassist # solo uno

Guarda el detalle por pregunta en ``salidas/evaluacion_rag_s07.json``.
"""

from __future__ import annotations

import argparse
import json
import time
from typing import Callable

import sys
from pathlib import Path

# Ejecutable desde la raíz del curso (python -m equipos.e1_devassist...) o desde equipos/e1_devassist/
_DIR_EQUIPO = str(Path(__file__).resolve().parents[1])
if _DIR_EQUIPO not in sys.path:
    sys.path.insert(0, _DIR_EQUIPO)

import entorno  # noqa: F401  (configura sys.path)  # noqa: E402
from comun import llm
from evals.metricas_rag import Resultado, checklist, evaluar
from rag.busqueda import cargar_preguntas
from rag.consultar import K, SISTEMA_DEVASSIST
from rag.consultar import responder as responder_rag

# Umbrales de DevAssist (justificación en docs/checklist_rag.md).
UMBRALES = {
    "recuperacion_hit": 0.90,
    "abstencion_correcta": 1.0,
    "cita_correcta": 0.80,
    "cobertura_respuesta": 0.60,
}

PROMPTS = {
    "referencia": (
        "Responde SOLO con la información de los fragmentos y cita cada dato con [n]. "
        "Si la respuesta no está en los fragmentos, responde «No consta en la documentación»."
    ),
    "devassist": SISTEMA_DEVASSIST,  # el que usa rag/consultar.py
}


def rag_devassist(sistema: str, k: int = K) -> Callable[[str], Resultado]:
    def responder(pregunta: str) -> Resultado:
        texto, resultados = responder_rag(pregunta, sistema, k)
        return Resultado(texto, [r["documento"] for r in resultados])

    return responder


def evaluar_prompt(nombre: str, preguntas: list[dict]) -> dict:
    respuestas: dict[str, Resultado] = {}
    responder = rag_devassist(PROMPTS[nombre])

    def responder_y_guardar(pregunta: str) -> Resultado:
        respuestas[pregunta] = responder(pregunta)
        return respuestas[pregunta]

    inicio = time.perf_counter()
    por_pregunta, agregado = evaluar(responder_y_guardar, preguntas)
    segundos = time.perf_counter() - inicio
    for fila, pregunta in zip(por_pregunta, preguntas):
        fila["respuesta"] = respuestas[pregunta["pregunta"]].texto
        fila["recuperados"] = respuestas[pregunta["pregunta"]].documentos
    return {"prompt": nombre, "agregado": agregado, "checklist": checklist(agregado, UMBRALES),
            "segundos_por_pregunta": round(segundos / len(preguntas), 2), "por_pregunta": por_pregunta}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prompt", choices=sorted(PROMPTS), action="append")
    args = parser.parse_args()
    preguntas = cargar_preguntas()
    informes = [evaluar_prompt(nombre, preguntas) for nombre in (args.prompt or list(PROMPTS))]

    print(f"Modelo: {llm.MODELO_CHAT} · embeddings: {llm.MODELO_EMBEDDINGS} · k = {K} · "
          f"{sum(1 for p in preguntas if p['fuente'])} preguntas con fuente y "
          f"{sum(1 for p in preguntas if not p['fuente'])} sin fuente\n")
    for informe in informes:
        print(f"## Prompt «{informe['prompt']}» ({informe['segundos_por_pregunta']} s por pregunta)\n")
        print("| Criterio | Valor | Umbral | ¿Cumple? |\n|---|---:|---:|---|")
        for fila in informe["checklist"]:
            print(f"| {fila['criterio']} | {fila['valor']} | {fila['umbral']} | {'Sí' if fila['cumple'] else '**No**'} |")
        print("\nPreguntas con algún fallo:")
        for fila in informe["por_pregunta"]:
            metricas = {k: v for k, v in fila.items() if k in UMBRALES}
            if not all(v is True or (isinstance(v, float) and v >= UMBRALES[k]) for k, v in metricas.items()):
                print(f"- {fila['id']} {metricas} → {fila['respuesta'][:140]!r}")
        print()

    sufijo = "" if not args.prompt else "_" + "_".join(args.prompt)  # no pisar la evaluación completa
    salida = entorno.CARPETA_SALIDAS / f"evaluacion_rag_s07{sufijo}.json"
    salida.parent.mkdir(exist_ok=True)
    salida.write_text(json.dumps(informes, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Detalle guardado en {salida.relative_to(entorno.RAIZ_PROYECTO)}")


if __name__ == "__main__":
    main()
