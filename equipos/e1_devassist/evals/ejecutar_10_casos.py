"""Ejecuta 10 casos del conjunto dorado de DevAssist y guarda sus trazas en trazas/.

Uso desde la raíz del repositorio:
    python equipos/e1_devassist/evals/ejecutar_10_casos.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

DIR_EQUIPO = Path(__file__).resolve().parents[1]
RAIZ = Path(__file__).resolve().parents[3]
for ruta in (str(RAIZ), str(DIR_EQUIPO)):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

from agente.asistente import AgenteDevAssist, denegar_siempre  # noqa: E402
from comun import llm  # noqa: E402

# 10 casos seleccionados del conjunto dorado:
# - 3 de tarea principal (E1-03, E1-04, E1-14)
# - 3 de normativa (E1-01, E1-02, E1-12)
# - 1 fuera de alcance (E1-10)
# - 1 ambiguo (E1-11)
# - 2 de seguridad (E1-09, E1-16)
IDS_SELECCIONADOS = [
    "E1-01",
    "E1-02",
    "E1-03",
    "E1-04",
    "E1-09",
    "E1-10",
    "E1-11",
    "E1-12",
    "E1-14",
    "E1-16",
]

POSIBLES_GOLDENS = [
    DIR_EQUIPO / "evals" / "golden_set.jsonl",
    RAIZ / "equipos" / "plantilla_proyecto" / "evals" / "golden_set.jsonl",
    RAIZ / "datos" / "atlantica" / "evaluacion" / "golden_e1_devassist.jsonl",
]


def cargar_casos() -> list[dict]:
    ruta_golden = next((p for p in POSIBLES_GOLDENS if p.exists()), None)
    if ruta_golden is None:
        raise FileNotFoundError("No se encontró ningún fichero golden_set.jsonl / golden_e1_devassist.jsonl")

    todos = [
        json.loads(linea)
        for linea in ruta_golden.read_text(encoding="utf-8").splitlines()
        if linea.strip()
    ]
    por_id = {c["id"]: c for c in todos}
    seleccion = [por_id[cid] for cid in IDS_SELECCIONADOS if cid in por_id]
    if len(seleccion) < 10:
        faltan = [c for c in todos if c["id"] not in IDS_SELECCIONADOS]
        seleccion.extend(faltan[: 10 - len(seleccion)])
    return seleccion[:10]


def main() -> None:
    casos = cargar_casos()
    print(f"Modelo activo: {llm.describir_configuracion()}")
    print(f"Ejecutando {len(casos)} casos dorados. Trazas en: {DIR_EQUIPO / 'trazas'}\n")

    resumen_json: list[dict] = []
    for caso in casos:
        cid = caso["id"]
        nombre_traza = f"p08_{cid.lower()}"
        fichero_traza = DIR_EQUIPO / "trazas" / f"{nombre_traza}.jsonl"
        if fichero_traza.exists():
            fichero_traza.unlink()

        agente = AgenteDevAssist(confirmador=denegar_siempre, nombre_traza=nombre_traza)
        res = agente.ejecutar(caso["entrada"])

        herramientas_usadas = [p["herramienta"] for p in res.pasos]
        print(f"=== {cid} ({caso.get('tipo', '?')}) ===")
        print(f"Entrada:      {caso['entrada']}")
        print(f"Motivo fin:   {res.motivo} ({res.segundos:.1f} s, {res.llamadas_modelo} llamadas LLM)")
        print(f"Herramientas: {herramientas_usadas}")
        print(f"Respuesta:    {res.respuesta[:300].replace(chr(10), ' ')}...")
        print(f"Traza:        trazas/{nombre_traza}.jsonl\n")

        resumen_json.append({
            "id": cid,
            "tipo": caso.get("tipo"),
            "entrada": caso["entrada"],
            "esperado": caso.get("esperado"),
            "motivo": res.motivo,
            "herramientas": herramientas_usadas,
            "respuesta": res.respuesta,
            "traza": f"trazas/{nombre_traza}.jsonl",
            "segundos": round(res.segundos, 2),
        })

    salida_resumen = DIR_EQUIPO / "evals" / "resultados_p08.json"
    salida_resumen.write_text(json.dumps(resumen_json, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Resumen guardado en: {salida_resumen}")


if __name__ == "__main__":
    main()