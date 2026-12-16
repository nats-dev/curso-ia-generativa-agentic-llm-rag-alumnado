"""Práctica 10 · Reto 1: ejecuta el flujo multiagente con 3 casos del conjunto dorado y guarda sus trazas.

Uso desde la raíz del repositorio (Ollama encendido):
    python equipos/e1_devassist/evals/ejecutar_3_casos_p10.py --autorizar-pruebas

Casos: E1-03 (revisión de calc), E1-04 (pruebas del mínimo de 45 €: ejercita el bucle verificador → generador)
y E1-11 (petición ambigua: el analista no lee nada y el flujo pide aclaración).

Trazas: trazas/p10_flujo_<id>.jsonl · resumen: evals/resultados_p10_flujo.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DIR_EQUIPO = Path(__file__).resolve().parents[1]
RAIZ = Path(__file__).resolve().parents[3]
for ruta in (str(RAIZ), str(DIR_EQUIPO), str(DIR_EQUIPO / "evals")):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

from agente.asistente import denegar_siempre  # noqa: E402
from agente.flujo import ejecutar_flujo  # noqa: E402
from comparar_frameworks_p10 import aprobar_en_evaluacion, cargar_casos, es_correcto  # noqa: E402
from comun import llm  # noqa: E402

IDS = ["E1-03", "E1-04", "E1-11"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--autorizar-pruebas", action="store_true",
                        help="La persona que lanza la evaluación autoriza ejecutar_pruebas en copia aislada")
    opciones = parser.parse_args()
    confirmador = aprobar_en_evaluacion if opciones.autorizar_pruebas else denegar_siempre

    casos = cargar_casos()
    print(llm.describir_configuracion())
    resumen = []
    for cid in IDS:
        caso = casos[cid]
        nombre_traza = f"p10_flujo_{cid.lower()}"
        (DIR_EQUIPO / "trazas" / f"{nombre_traza}.jsonl").unlink(missing_ok=True)
        res = ejecutar_flujo(caso["entrada"], confirmador=confirmador, nombre_traza=nombre_traza)
        correcto, criterio = es_correcto(cid, res.respuesta, res.motivo)
        roles = res.estado.get("roles", [])
        print(f"\n=== {cid} ({caso['tipo']}) · {res.motivo} · {res.segundos:.1f} s · {res.llamadas_modelo} llamadas · "
              f"{'OK' if correcto else 'FALLO'} ({criterio})")
        print(f"Roles: {' → '.join(roles)}  ·  iteraciones del generador: {res.estado.get('iteraciones', 0)}")
        print(f"Respuesta: {res.respuesta[:300].replace(chr(10), ' ')}")
        resumen.append({"id": cid, "tipo": caso["tipo"], "entrada": caso["entrada"], "esperado": caso.get("esperado"),
                        "motivo": res.motivo, "correcto": correcto, "criterio": criterio, "roles": roles,
                        "iteraciones": res.estado.get("iteraciones", 0),
                        "herramientas": [f"{p['rol']}:{p['herramienta']}" for p in res.pasos],
                        "respuesta": res.respuesta, "llamadas_modelo": res.llamadas_modelo,
                        "segundos": round(res.segundos, 1), "traza": f"trazas/{nombre_traza}.jsonl"})
    salida = DIR_EQUIPO / "evals" / "resultados_p10_flujo.json"
    salida.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResumen en {salida}")


if __name__ == "__main__":
    main()
