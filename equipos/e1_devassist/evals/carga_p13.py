"""Práctica 13 · Prueba de carga del motor de inferencia de DevAssist con 1, 4 y 8 usuarios simultáneos.

Cada petición es la que hace DevAssist en una pregunta normativa: su prompt de sistema, los fragmentos de la
guía que devolvería el RAG y la pregunta. Así se mide el motor con peticiones del tamaño real del asistente.

    python -m equipos.e1_devassist.evals.carga_p13 --url http://ia-network.tail863ab0.ts.net:8000/v1 --modelo Qwen/Qwen3-8B-AWQ --max-tokens 600 --etiqueta vllm
    python -m equipos.e1_devassist.evals.carga_p13 --url http://ia-network.tail863ab0.ts.net:8080/v1 --modelo gemma4:12b --max-tokens 600 --etiqueta servidor_gemma4_12b
    python -m equipos.e1_devassist.evals.carga_p13 --url http://ia-network.tail863ab0.ts.net:8080/v1 --modelo qwen3:8b --max-tokens 600 --etiqueta servidor_qwen3_8b

El puerto 8000 es el vLLM del servidor (turno del 21/12, de 11:35 a 11:43); el 8080, su Ollama.

El máximo por respuesta es de 600 tokens: Qwen3 razona antes de responder y con 200 puede devolver un texto vacío.
Las medidas del 18/12 (``carga_ollama_local.json`` y ``carga_gpu.json``) se hicieron con ``--max-tokens 200``.
El fichero se guarda después de cada ronda, así que una prueba interrumpida conserva las rondas terminadas.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Any

DIR_EQUIPO = Path(__file__).resolve().parents[1]
RAIZ = Path(__file__).resolve().parents[3]
for _ruta in (str(RAIZ), str(DIR_EQUIPO)):
    if _ruta not in sys.path:
        sys.path.insert(0, _ruta)

from comun import llm  # noqa: E402
from equipos.e1_devassist.evals.evaluar_p13 import SALIDAS, percentil  # noqa: E402

CONTEXTO = """[1] 04_guia_estilo_python.md › 4. Importes y cálculos monetarios
- Los importes nunca se representan con float. Se usa decimal.Decimal.
- Los importes se redondean a 2 decimales con ROUND_HALF_UP solo al final del cálculo.
- Los porcentajes se expresan como Decimal("0.21"), no como 21.
[2] 04_guia_estilo_python.md › 1. Versión y herramientas
- Versión de Python: 3.12. Formato automático con black, longitud de línea 100.
[3] 04_guia_estilo_python.md › 3. Tipos y documentación
- Las anotaciones de tipo son obligatorias en todas las funciones y métodos públicos."""
PREGUNTA = "¿Puedo usar float para calcular el precio de un envío? Explícalo con un ejemplo corto."


def mensajes() -> list[dict[str, str]]:
    from agente.asistente import SISTEMA_DEVASSIST

    return [{"role": "system", "content": SISTEMA_DEVASSIST},
            {"role": "user", "content": f"Fragmentos de la documentación:\n{CONTEXTO}\n\nPregunta: {PREGUNTA}"}]


async def una_peticion(cliente: Any, modelo: str, max_tokens: int) -> dict[str, Any]:
    inicio = time.perf_counter()
    try:
        respuesta = await cliente.chat.completions.create(model=modelo, messages=mensajes(), max_tokens=max_tokens,
                                                          temperature=0)
        tokens = respuesta.usage.completion_tokens if respuesta.usage else 0
        texto = respuesta.choices[0].message.content or ""
        return {"ok": True, "segundos": time.perf_counter() - inicio, "tokens": tokens, "vacia": not texto.strip()}
    except Exception as error:  # noqa: BLE001 - un error es un dato de la prueba de carga
        return {"ok": False, "segundos": time.perf_counter() - inicio, "tokens": 0, "error": type(error).__name__}


async def usuario(cliente: Any, modelo: str, peticiones: int, max_tokens: int) -> list[dict[str, Any]]:
    return [await una_peticion(cliente, modelo, max_tokens) for _ in range(peticiones)]


def resumen(resultados: list[dict[str, Any]], duracion: float) -> dict[str, Any]:
    correctas = [r for r in resultados if r["ok"]]
    latencias = [r["segundos"] for r in correctas]
    return {"peticiones": len(resultados), "errores": len(resultados) - len(correctas),
            "latencia_p50": round(percentil(latencias, 50), 2), "latencia_p95": round(percentil(latencias, 95), 2),
            "tokens_por_segundo": round(sum(r["tokens"] for r in correctas) / duracion, 1) if duracion else 0.0,
            "peticiones_por_segundo": round(len(correctas) / duracion, 2) if duracion else 0.0}


async def prueba(cliente: Any, modelo: str, usuarios: int, peticiones: int, max_tokens: int) -> dict[str, Any]:
    inicio = time.perf_counter()
    listas = await asyncio.gather(*(usuario(cliente, modelo, peticiones, max_tokens) for _ in range(usuarios)))
    duracion = time.perf_counter() - inicio
    resultados = [r for lista in listas for r in lista]
    return {"usuarios": usuarios, **resumen(resultados, duracion), "duracion_s": round(duracion, 1),
            "respuestas_vacias": sum(r.get("vacia", False) for r in resultados),
            "tipos_de_error": sorted({r["error"] for r in resultados if "error" in r})}


def tabla(filas: list[dict[str, Any]]) -> str:
    lineas = ["| Usuarios | Peticiones | Errores | p50 (s) | p95 (s) | Tokens/s | Peticiones/s |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    lineas += [f"| {f['usuarios']} | {f['peticiones']} | {f['errores']} | {f['latencia_p50']} | {f['latencia_p95']} | "
               f"{f['tokens_por_segundo']} | {f['peticiones_por_segundo']} |" for f in filas]
    return "\n".join(lineas)


async def main() -> None:
    from openai import AsyncOpenAI

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default=llm.URL_BASE)
    parser.add_argument("--clave", default=llm.CLAVE_API)
    parser.add_argument("--modelo", default=llm.MODELO_CHAT)
    parser.add_argument("--usuarios", type=int, nargs="+", default=[1, 4, 8])
    parser.add_argument("--peticiones", type=int, default=2, help="Peticiones seguidas por usuario")
    parser.add_argument("--max-tokens", type=int, default=600, help="Máximo de tokens por respuesta")
    parser.add_argument("--etiqueta", default="ollama_local", help="Nombre del fichero de salida")
    args = parser.parse_args()

    cliente = AsyncOpenAI(base_url=args.url, api_key=args.clave, timeout=900)
    await una_peticion(cliente, args.modelo, 5)  # calentamiento: carga el modelo en memoria
    SALIDAS.mkdir(exist_ok=True)
    filas: list[dict[str, Any]] = []
    datos = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "url": args.url, "modelo": args.modelo,
             "peticiones_por_usuario": args.peticiones, "max_tokens": args.max_tokens, "filas": filas}
    for n in args.usuarios:
        filas.append(await prueba(cliente, args.modelo, n, args.peticiones, args.max_tokens))
        print(f"{n} usuarios: p95 {filas[-1]['latencia_p95']} s · {filas[-1]['tokens_por_segundo']} tokens/s", flush=True)
        if filas[-1]["errores"] or filas[-1]["respuestas_vacias"]:
            print(f"  AVISO: {filas[-1]['errores']} errores {filas[-1]['tipos_de_error']} · "
                  f"{filas[-1]['respuestas_vacias']} respuestas vacías", flush=True)
        (SALIDAS / f"carga_{args.etiqueta}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2),
                                                             encoding="utf-8")
    print(f"\nServidor {args.url} · modelo {args.modelo}\n\n{tabla(filas)}")


if __name__ == "__main__":
    asyncio.run(main())
