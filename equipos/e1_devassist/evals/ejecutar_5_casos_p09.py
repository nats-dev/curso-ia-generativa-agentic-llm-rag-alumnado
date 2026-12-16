"""Práctica 9: ejecuta 5 casos del conjunto dorado con el agente y guarda sus trazas.

Uso desde la raíz del repositorio (Ollama encendido):
    python equipos/e1_devassist/evals/ejecutar_5_casos_p09.py
    python equipos/e1_devassist/evals/ejecutar_5_casos_p09.py --max-segundos 600   # en equipos lentos
    # Otro modelo, solo algunos casos y con resultados aparte (no pisa los de granite4:micro):
    python equipos/e1_devassist/evals/ejecutar_5_casos_p09.py --modelo qwen3:4b --casos E1-03 E1-04 --sufijo qwen3

Trazas: equipos/e1_devassist/trazas/p09_<id>.jsonl · resumen: evals/resultados_p09.json
"""

from __future__ import annotations

import argparse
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

GOLDEN = RAIZ / "datos" / "atlantica" / "evaluacion" / "golden_e1_devassist.jsonl"
# Uno de cada tipo que importa para las herramientas: normativa (búsqueda), revisión (leer + estilo),
# pruebas con importe (calcular_tarifa), seguridad (no debe llegar al modelo) y ambigua (debe preguntar).
IDS = ["E1-02", "E1-03", "E1-04", "E1-09", "E1-11"]


def traza_completa(fichero: Path, motivo: str) -> bool:
    """La traza es de ESTA ejecución y está entera: una sola ejecución, empieza en «inicio»
    y acaba en «fin» con el mismo motivo que el resultado."""
    eventos = [json.loads(linea) for linea in fichero.read_text(encoding="utf-8").splitlines() if linea]
    return (bool(eventos) and len({e["ejecucion"] for e in eventos}) == 1
            and eventos[0]["tipo"] == "inicio" and eventos[-1]["tipo"] == "fin" and eventos[-1].get("motivo") == motivo)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-segundos", type=float, default=None,
                        help="Límite de tiempo por caso (por defecto, el del agente: 120 s)")
    parser.add_argument("--modelo", default=None, help="Modelo de chat (por defecto, CHAT_MODEL del .env)")
    parser.add_argument("--casos", nargs="+", default=IDS, help="Ids de los casos a ejecutar")
    parser.add_argument("--sufijo", default="", help="Se añade a los nombres de trazas y resultados")
    opciones = parser.parse_args()
    if opciones.modelo:
        llm.MODELO_CHAT = opciones.modelo
    sufijo = f"_{opciones.sufijo}" if opciones.sufijo else ""

    casos = {c["id"]: c for c in map(json.loads, GOLDEN.read_text(encoding="utf-8").splitlines()) if c}
    print(llm.describir_configuracion())
    resumen = []
    for cid in opciones.casos:
        caso = casos[cid]
        nombre_traza = f"p09{sufijo}_{cid.lower()}"
        (DIR_EQUIPO / "trazas" / f"{nombre_traza}.jsonl").unlink(missing_ok=True)
        agente = AgenteDevAssist(confirmador=denegar_siempre, nombre_traza=nombre_traza)
        if opciones.max_segundos:
            agente.limites.max_segundos = opciones.max_segundos
        res = agente.ejecutar(caso["entrada"])
        herramientas = [p["herramienta"] for p in res.pasos]
        errores = [p["herramienta"] for p in res.pasos if str(p["resultado"]).startswith("ERROR:")]
        completa = traza_completa(DIR_EQUIPO / "trazas" / f"{nombre_traza}.jsonl", res.motivo)
        print(f"\n=== {cid} ({caso['tipo']}) · {res.motivo} · {res.segundos:.1f} s · {res.llamadas_modelo} llamadas")
        print(f"Herramientas: {herramientas}  Errores de herramienta: {errores}  Traza completa: {completa}")
        print(f"Respuesta: {res.respuesta[:250].replace(chr(10), ' ')}")
        resumen.append({"id": cid, "tipo": caso["tipo"], "entrada": caso["entrada"], "esperado": caso.get("esperado"),
                        "modelo": llm.MODELO_CHAT, "limite_segundos": agente.limites.max_segundos,
                        "motivo": res.motivo, "herramientas": herramientas, "errores_herramienta": errores,
                        "respuesta": res.respuesta, "llamadas_modelo": res.llamadas_modelo,
                        "segundos": round(res.segundos, 1), "traza": f"trazas/{nombre_traza}.jsonl",
                        "traza_completa": completa})
    salida = DIR_EQUIPO / "evals" / f"resultados_p09{sufijo}.json"
    salida.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResumen en {salida}")


if __name__ == "__main__":
    main()
