"""Calibración de un modelo como juez: lo compara con las notas del equipo y con los errores inyectados.

No toca los informes ni las validaciones de ``salidas/``: escribe ``salidas/calibracion_<modelo>.json``.

    python -m equipos.e1_devassist.documental.calibrar_juez                                   # granite4:micro
    LLM_TIMEOUT=3600 python -m equipos.e1_devassist.documental.calibrar_juez --modelo qwen3:4b --num-ctx 8192
"""

from __future__ import annotations

import argparse
import json
import re
import time
from typing import Any

from comun import llm

from .generar import ENTRADAS, SALIDAS, datos_para_llm
from .validacion import CRITERIOS, MUTACIONES, _datos_desde, cargar, juzgar

# Notas del equipo con la rúbrica (fidelidad, cobertura, pruebas, refactorización, claridad); ver
# docs/informe_validacion.md §4. Si el equipo cambia sus notas, se cambian aquí.
NOTAS_EQUIPO: dict[str, tuple[int, int, int, int, int]] = {
    "tarifas/calculo.py": (1, 2, 1, 1, 2),
    "tarifas/descuentos.py": (1, 1, 1, 1, 2),
    "documental/entradas/precio_iva.py": (2, 2, 1, 2, 1),
    "documental/entradas/rutas.py": (2, 2, 2, 1, 2),
    "documental/entradas/informe_envios.py": (0, 1, 1, 1, 1),
}

# Errores inyectados que afectan a la redacción y el criterio que debería bajar el juez. Los demás (línea cambiada,
# fila borrada) están en las tablas, que el juez no ve: son cosa de las comprobaciones deterministas.
MUTACION_CRITERIO = {"borrar_seccion_4": "pruebas", "cifra_inventada": "fidelidad",
                     "contradice_pruebas": "pruebas", "regla_inventada": "fidelidad"}


def cumple(notas: dict[str, int]) -> bool:
    return notas["fidelidad"] == 2 and sum(notas.values()) >= 7


def _juzgar(informe: str, registro: dict[str, Any], modelo: str, num_ctx: int | None = None) -> dict[str, Any]:
    inicio = time.perf_counter()
    juicio = juzgar(informe, datos_para_llm(_datos_desde(registro)), modelo, num_ctx)
    notas = {c: getattr(juicio, c) for c in CRITERIOS}
    return {"notas": notas, "total": juicio.total, "cumple": juicio.cumple, "motivos": juicio.motivos,
            "segundos": round(time.perf_counter() - inicio)}


def calibrar(modelo: str, num_ctx: int | None = None) -> dict[str, Any]:
    documentos = []
    for ruta in ENTRADAS:
        informe, registro = cargar(ruta)
        juez = _juzgar(informe, registro, modelo, num_ctx)
        equipo = dict(zip(CRITERIOS, NOTAS_EQUIPO[ruta]))
        documentos.append({"ruta": ruta, "juez": juez, "equipo": {"notas": equipo, "total": sum(equipo.values()),
                                                                   "cumple": cumple(equipo)}})
        print(f"{ruta}: juez {juez['total']} ({juez['segundos']} s) · equipo {sum(equipo.values())}", flush=True)

    informe, registro = cargar("tarifas/calculo.py")
    original = documentos[0]["juez"]
    mutaciones = []
    for nombre, criterio in MUTACION_CRITERIO.items():
        juez = _juzgar(MUTACIONES[nombre](informe), registro, modelo, num_ctx)
        detecta = juez["notas"][criterio] < original["notas"][criterio] or not juez["cumple"]
        mutaciones.append({"mutacion": nombre, "criterio": criterio, "juez": juez, "detecta": detecta})
        print(f"{nombre}: juez {juez['total']} cumple={juez['cumple']} detecta={detecta} ({juez['segundos']} s)", flush=True)

    acuerdo = sum(d["juez"]["cumple"] == d["equipo"]["cumple"] for d in documentos)
    diferencia = sum(d["juez"]["total"] - d["equipo"]["total"] for d in documentos) / len(documentos)
    detectados = sum(m["detecta"] for m in mutaciones)
    return {"modelo_juez": modelo, "num_ctx": num_ctx or "por defecto del servidor (4096)", "acuerdo_cumple": f"{acuerdo}/{len(documentos)}",
            "diferencia_media": round(diferencia, 1), "errores_inyectados_detectados": f"{detectados}/{len(mutaciones)}",
            "calibrado": acuerdo >= 4 and detectados >= 3, "documentos": documentos, "mutaciones": mutaciones}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--modelo", default=llm.MODELO_CHAT)
    parser.add_argument("--num-ctx", type=int, default=None, help="Ventana de contexto (API nativa de Ollama)")
    argumentos = parser.parse_args()
    modelo, num_ctx = argumentos.modelo, argumentos.num_ctx
    resultado = calibrar(modelo, num_ctx)
    nombre = re.sub(r"[^a-z0-9]+", "_", modelo.lower())
    salida = SALIDAS / f"calibracion_{nombre}.json"
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print({k: v for k, v in resultado.items() if k not in {"documentos", "mutaciones"}})


if __name__ == "__main__":
    main()
