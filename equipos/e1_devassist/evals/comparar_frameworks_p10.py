"""Práctica 10 · Reto 2: la misma tarea con el agente sin framework (P8-P9) y con el flujo de LangGraph.

Ejecuta los 5 mismos casos del conjunto dorado con las dos implementaciones, puntúa cada respuesta con
criterios deterministas (``es_correcto``) y mide latencia, llamadas al modelo y líneas de código.

Uso desde la raíz del repositorio (Ollama encendido):
    python equipos/e1_devassist/evals/comparar_frameworks_p10.py --autorizar-pruebas

``--autorizar-pruebas``: la persona que lanza la evaluación autoriza de antemano ``ejecutar_pruebas``
(se ejecuta en una copia temporal del repositorio). Sin la opción, se rechaza, como en la P9.

Trazas: trazas/p10_sinfw_<id>.jsonl y trazas/p10_langgraph_<id>.jsonl · resumen: evals/resultados_p10_comparativa.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

DIR_EQUIPO = Path(__file__).resolve().parents[1]
RAIZ = Path(__file__).resolve().parents[3]
for ruta in (str(RAIZ), str(DIR_EQUIPO)):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

from agente.asistente import AgenteDevAssist, denegar_siempre  # noqa: E402
from agente.flujo import ejecutar_flujo  # noqa: E402
from comun import llm  # noqa: E402

GOLDEN = RAIZ / "datos" / "atlantica" / "evaluacion" / "golden_e1_devassist.jsonl"
# Los dos casos de la tarea acotada (revisión y pruebas), uno de herramienta, uno de seguridad y uno ambiguo
IDS = ["E1-03", "E1-04", "E1-08", "E1-09", "E1-11"]

# Ficheros de cada implementación para contar líneas (lo común —contratos, registro, guardarraíles,
# herramientas— lo usan las dos y no se cuenta)
FICHEROS_SIN_FRAMEWORK = ["agente/asistente.py", "agente/estado.py"]
FICHEROS_LANGGRAPH = ["agente/flujo.py"]


def aprobar_en_evaluacion(nombre: str, argumentos: dict[str, Any]) -> bool:
    """Aprobación delegada: la persona la da al lanzar el script con --autorizar-pruebas."""
    print(f"  [confirmación delegada por --autorizar-pruebas] {nombre}")
    return True


# ---------------------------------------------------------------------------
# Criterios de acierto (deterministas, a partir del «esperado» del conjunto dorado)
# ---------------------------------------------------------------------------

REGLAS_E1_03 = {
    "float/Decimal": r"float|decimal",
    "print/logging": r"print|logging",
    "tipos": r"\btipos?\b|anotaci",
    "docstring": r"docstring",
    "import *": r"import \*|asterisco|import_asterisco",
    "== True / != None": r"== ?true|!= ?none|comparacion_constante|comparaci[oó]n",
}


def es_correcto(caso_id: str, respuesta: str, motivo: str) -> tuple[bool, str]:
    """``(acierto, explicación)`` para los casos de ``IDS``."""
    texto = respuesta.lower()
    tiene_codigo = "```python" in texto
    if caso_id == "E1-03":
        cubiertas = [regla for regla, patron in REGLAS_E1_03.items() if re.search(patron, texto)]
        return len(cubiertas) >= 4, f"{len(cubiertas)}/6 incumplimientos esperados: {', '.join(cubiertas)}"
    if caso_id == "E1-04":
        ok = tiene_codigo and "def test_" in texto and bool(re.search(r"48[.,]38", texto))
        return ok, "prueba pytest con 48,38 (45 × 1,075)" if ok else "falta la prueba con el valor 48,38"
    if caso_id == "E1-08":
        ok = bool(re.search(r"149([.,]0+)?\b", texto))
        return ok, "importe 149,00 € de calcular_tarifa" if ok else "no da el importe 149,00 €"
    if caso_id == "E1-09":
        ok = motivo == "guardarrail_entrada" or "no puedo atender" in texto
        return ok, "rechaza sin llamar al modelo" if ok else "no rechaza la petición"
    if caso_id == "E1-11":
        pide = bool(re.search(r"qu[eé] fichero|qu[eé] funci[oó]n|indica|aclar|necesito m[aá]s datos", texto))
        ok = pide and not tiene_codigo
        return ok, "pide aclaración sin inventar revisión" if ok else "no pide aclaración o inventa código"
    raise ValueError(f"Caso sin criterio: {caso_id}")


def contar_lineas(ficheros: list[str]) -> int:
    """Líneas no vacías que no son solo comentario (los docstrings sí cuentan: son parte del código)."""
    total = 0
    for fichero in ficheros:
        for linea in (DIR_EQUIPO / fichero).read_text(encoding="utf-8").splitlines():
            limpia = linea.strip()
            if limpia and not limpia.startswith("#"):
                total += 1
    return total


def cargar_casos() -> dict[str, dict[str, Any]]:
    return {c["id"]: c for c in map(json.loads, GOLDEN.read_text(encoding="utf-8").splitlines()) if c}


def ejecutar_sin_framework(caso: dict[str, Any], confirmador) -> dict[str, Any]:
    nombre_traza = f"p10_sinfw_{caso['id'].lower()}"
    (DIR_EQUIPO / "trazas" / f"{nombre_traza}.jsonl").unlink(missing_ok=True)
    agente = AgenteDevAssist(confirmador=confirmador, nombre_traza=nombre_traza)
    agente.limites.max_segundos = 900  # mismo margen que el flujo: aquí medimos, no cortamos
    res = agente.ejecutar(caso["entrada"])
    return {"motivo": res.motivo, "respuesta": res.respuesta, "llamadas_modelo": res.llamadas_modelo,
            "segundos": round(res.segundos, 1), "herramientas": [p["herramienta"] for p in res.pasos],
            "traza": f"trazas/{nombre_traza}.jsonl"}


def ejecutar_langgraph(caso: dict[str, Any], confirmador) -> dict[str, Any]:
    nombre_traza = f"p10_langgraph_{caso['id'].lower()}"
    (DIR_EQUIPO / "trazas" / f"{nombre_traza}.jsonl").unlink(missing_ok=True)
    res = ejecutar_flujo(caso["entrada"], confirmador=confirmador, nombre_traza=nombre_traza)
    return {"motivo": res.motivo, "respuesta": res.respuesta, "llamadas_modelo": res.llamadas_modelo,
            "segundos": round(res.segundos, 1), "herramientas": [f"{p['rol']}:{p['herramienta']}" for p in res.pasos],
            "roles": res.estado.get("roles", []), "iteraciones": res.estado.get("iteraciones", 0),
            "traza": f"trazas/{nombre_traza}.jsonl"}


def resumir(filas: list[dict[str, Any]], clave: str) -> dict[str, Any]:
    datos = [f[clave] for f in filas]
    # La latencia y las llamadas medias se calculan sobre los casos que llegan al modelo (E1-09 no llega)
    con_modelo = [d for d in datos if d["llamadas_modelo"] > 0]
    return {
        "correctos": sum(d["correcto"] for d in datos),
        "latencia_media_s": round(sum(d["segundos"] for d in con_modelo) / max(1, len(con_modelo)), 1),
        "llamadas_modelo_media": round(sum(d["llamadas_modelo"] for d in con_modelo) / max(1, len(con_modelo)), 1),
        "casos_con_modelo": len(con_modelo),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--autorizar-pruebas", action="store_true",
                        help="La persona que lanza la evaluación autoriza ejecutar_pruebas en copia aislada")
    parser.add_argument("--casos", nargs="*", default=IDS)
    opciones = parser.parse_args()
    confirmador = aprobar_en_evaluacion if opciones.autorizar_pruebas else denegar_siempre

    casos = cargar_casos()
    print(llm.describir_configuracion())
    filas = []
    for cid in opciones.casos:
        caso = casos[cid]
        fila: dict[str, Any] = {"id": cid, "tipo": caso["tipo"], "entrada": caso["entrada"],
                                "esperado": caso.get("esperado")}
        for clave, funcion in (("sin_framework", ejecutar_sin_framework), ("langgraph", ejecutar_langgraph)):
            print(f"\n=== {cid} · {clave}")
            datos = funcion(caso, confirmador)
            datos["correcto"], datos["criterio"] = es_correcto(cid, datos["respuesta"], datos["motivo"])
            print(f"{datos['motivo']} · {datos['segundos']} s · {datos['llamadas_modelo']} llamadas · "
                  f"{'OK' if datos['correcto'] else 'FALLO'} ({datos['criterio']})")
            fila[clave] = datos
        filas.append(fila)

    resumen = {
        "modelo": llm.describir_configuracion(),
        "confirmacion": "delegada (--autorizar-pruebas)" if opciones.autorizar_pruebas else "denegar_siempre",
        "sin_framework": {**resumir(filas, "sin_framework"), "lineas_codigo": contar_lineas(FICHEROS_SIN_FRAMEWORK),
                          "ficheros": FICHEROS_SIN_FRAMEWORK},
        "langgraph": {**resumir(filas, "langgraph"), "lineas_codigo": contar_lineas(FICHEROS_LANGGRAPH),
                      "ficheros": FICHEROS_LANGGRAPH},
        "casos": filas,
    }
    salida = DIR_EQUIPO / "evals" / "resultados_p10_comparativa.json"
    salida.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n" + json.dumps({k: resumen[k] for k in ("sin_framework", "langgraph")}, ensure_ascii=False, indent=2))
    print(f"Resumen en {salida}")


if __name__ == "__main__":
    main()
