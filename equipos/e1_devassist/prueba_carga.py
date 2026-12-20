"""Prueba de carga prudente del servidor compartido del curso (E1 · DevAssist).

Sube la concurrencia poco a poco (1, 2, 4 peticiones simultáneas), con peticiones
cortas y un solo modelo, y se detiene sola si hay errores, si el servidor se
vuelve lento o si se acerca el final de vuestra franja.

Uso (desde la raíz del repo, con Tailscale activo):

    python equipos/e1_devassist/prueba_carga.py --hasta 12:30
    python equipos/e1_devassist/prueba_carga.py --modelo gemma4:12b --hasta 15:00

Lee del .env de la raíz: SERVIDOR_CURSO_URL, SERVIDOR_CURSO_CLAVE y SERVIDOR_CURSO_MODELO.
Guarda los resultados en resultados_carga.csv (se añaden filas, no se borra nada).
Parada de emergencia: Ctrl+C.
"""

from __future__ import annotations

import argparse
import csv
import os
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from equipos.e1_devassist.evals.evaluar_p13 import percentil  # noqa: E402

load_dotenv(RAIZ / ".env")

URL = os.getenv("SERVIDOR_CURSO_URL", "")
CLAVE = os.getenv("SERVIDOR_CURSO_CLAVE", "ollama")
MODELO = os.getenv("SERVIDOR_CURSO_MODELO", "granite4:micro")

PROMPTS = [
    "Resume en dos frases qué es una función pura.",
    "Explica brevemente qué hace un linter.",
    "¿Qué es un test unitario? Responde en 3 líneas.",
    "Da un ejemplo corto de buen nombre para una variable en Python.",
    "¿Para qué sirve un archivo .gitignore? Una frase.",
    "Explica qué es la complejidad ciclomática en pocas palabras.",
]

CAMPOS_CSV = [
    "fecha", "modelo", "concurrencia", "peticiones", "errores",
    "lat_media_s", "lat_p95_s", "lat_max_s",
    "tok_s_por_peticion", "tok_s_total", "duracion_s",
]

parar = threading.Event()
motivo_parada = ""


def hora_limite(texto: str | None) -> datetime | None:
    """Convierte 'HH:MM' en el datetime de hoy, restando 10 minutos de margen."""
    if not texto:
        return None
    try:
        h, m = map(int, texto.split(":"))
    except ValueError as error:
        raise ValueError("Usa el formato HH:MM.") from error
    if not 0 <= h < 24 or not 0 <= m < 60:
        raise ValueError("La hora debe estar entre 00:00 y 23:59.")
    fin = datetime.now().replace(hour=h, minute=m, second=0, microsecond=0)
    return fin - timedelta(minutes=10)


def detener(motivo: str) -> None:
    global motivo_parada
    if not parar.is_set():
        motivo_parada = motivo
        parar.set()
        print(f"\n  [STOP] {motivo}")


def una_peticion(cliente: OpenAI, modelo: str, indice: int, max_tokens: int,
                 limite: datetime | None) -> dict | None:
    """Hace una petición y devuelve sus medidas; None si no llegó a lanzarse."""
    if parar.is_set():
        return None
    if limite and datetime.now() >= limite:
        detener("Se acerca el final de la franja (margen de 10 min).")
        return None
    inicio = time.perf_counter()
    try:
        r = cliente.chat.completions.create(
            model=modelo,
            messages=[{"role": "user", "content": PROMPTS[indice % len(PROMPTS)]}],
            max_tokens=max_tokens,
            temperature=0,
        )
        seg = time.perf_counter() - inicio
        tokens = r.usage.completion_tokens if r.usage else 0
        return {"ok": True, "seg": seg, "tokens": tokens}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "seg": time.perf_counter() - inicio, "tokens": 0,
                "error": str(e)[:120]}


def ejecutar_nivel(cliente: OpenAI, modelo: str, concurrencia: int, peticiones: int,
                   max_tokens: int, max_errores: int, limite: datetime | None) -> dict:
    resultados: list[dict] = []
    bloqueo = threading.Lock()
    errores = 0
    inicio = time.perf_counter()

    def trabajo(i: int) -> None:
        nonlocal errores
        res = una_peticion(cliente, modelo, i, max_tokens, limite)
        if res is None:
            return
        with bloqueo:
            resultados.append(res)
            if not res["ok"]:
                errores += 1
                print(f"     error: {res.get('error')}")
                if errores >= max_errores:
                    detener(f"{errores} errores seguidos en este nivel.")

    with ThreadPoolExecutor(max_workers=concurrencia) as pool:
        list(pool.map(trabajo, range(peticiones)))

    duracion = time.perf_counter() - inicio
    buenas = [r for r in resultados if r["ok"]]
    lat = [r["seg"] for r in buenas]
    tok_pet = [r["tokens"] / r["seg"] for r in buenas if r["seg"] > 0]
    total_tokens = sum(r["tokens"] for r in buenas)
    return {
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "modelo": modelo,
        "concurrencia": concurrencia,
        "peticiones": len(resultados),
        "errores": errores,
        "lat_media_s": round(statistics.mean(lat), 2) if lat else "",
        "lat_p95_s": round(percentil(lat, 95), 2) if lat else "",
        "lat_max_s": round(max(lat), 2) if lat else "",
        "tok_s_por_peticion": round(statistics.mean(tok_pet), 1) if tok_pet else "",
        "tok_s_total": round(total_tokens / duracion, 1) if duracion else "",
        "duracion_s": round(duracion, 1),
    }


def guardar(fila: dict, ruta: Path) -> None:
    nuevo = not ruta.exists()
    with ruta.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_CSV)
        if nuevo:
            w.writeheader()
        w.writerow(fila)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modelo", default=MODELO,
                    help="Un solo modelo por prueba (por defecto SERVIDOR_CURSO_MODELO)")
    ap.add_argument("--niveles", default="1,2,4",
                    help="Concurrencias a probar, separadas por comas (máx. 4)")
    ap.add_argument("--peticiones", type=int, default=3,
                    help="Peticiones POR HILO en cada nivel (por defecto 3)")
    ap.add_argument("--max-tokens", type=int, default=100)
    ap.add_argument("--max-errores", type=int, default=2,
                    help="Se corta la prueba al llegar a este número de errores")
    ap.add_argument("--limite-seg", type=float, default=60.0,
                    help="No se sube de nivel si la latencia media supera esto")
    ap.add_argument("--hasta", help="Fin de vuestra franja (HH:MM); se para 10 min antes")
    ap.add_argument("--salida", default="resultados_carga.csv")
    args = ap.parse_args()

    niveles = [int(n) for n in args.niveles.split(",")]
    if max(niveles) > 4:
        print("Máximo 4 peticiones simultáneas (el tamaño del equipo). Acordado con el docente.")
        return 2

    if not URL:
        print("Falta SERVIDOR_CURSO_URL en el .env. No se lanza la prueba.")
        return 2
    if not args.hasta:
        print("Indica --hasta con el final de tu franja horaria. No se lanza la prueba.")
        return 2
    try:
        limite = hora_limite(args.hasta)
    except ValueError as error:
        print(f"Hora límite no válida: {error} No se lanza la prueba.")
        return 2
    if limite is None:
        print("Indica --hasta con el final de tu franja horaria. No se lanza la prueba.")
        return 2
    if datetime.now() >= limite:
        print("Ya estás dentro del margen final de la franja. No se lanza la prueba.")
        return 2

    cliente = OpenAI(base_url=URL, api_key=CLAVE, timeout=120, max_retries=0)
    ruta = Path(args.salida)
    print(f"Servidor: {URL}\nModelo: {args.modelo} · niveles: {niveles} · "
          f"{args.peticiones} peticiones por hilo · max_tokens {args.max_tokens}")

    print("\nCalentamiento (carga del modelo, no cuenta)...")
    try:
        cliente.chat.completions.create(
            model=args.modelo, messages=[{"role": "user", "content": "Hola"}], max_tokens=5)
    except Exception as e:  # noqa: BLE001
        print(f"  [ERR] No hay conexión o el modelo no existe: {e}")
        print("  Revisa Tailscale y el nombre del modelo. No se continúa.")
        return 1

    try:
        for n in niveles:
            if parar.is_set():
                break
            print(f"\n== Nivel: {n} petición(es) simultánea(s)")
            fila = ejecutar_nivel(cliente, args.modelo, n, n * args.peticiones,
                                  args.max_tokens, args.max_errores, limite)
            guardar(fila, ruta)
            print(f"  peticiones {fila['peticiones']} · errores {fila['errores']} · "
                  f"latencia media {fila['lat_media_s']} s (p95 {fila['lat_p95_s']}) · "
                  f"{fila['tok_s_por_peticion']} tok/s por petición · "
                  f"{fila['tok_s_total']} tok/s total")
            if fila["errores"] and not parar.is_set():
                detener("Hubo errores: no se sube de nivel.")
            elif fila["lat_media_s"] != "" and fila["lat_media_s"] > args.limite_seg:
                detener(f"Latencia media > {args.limite_seg:.0f} s: no se sube de nivel.")
            elif n != niveles[-1] and not parar.is_set():
                print("  Pausa de 5 s antes del siguiente nivel...")
                time.sleep(5)
    except KeyboardInterrupt:
        parar.set()
        print("\n  Interrumpido por el usuario.")

    print(f"\nResultados en {ruta.resolve()}")
    if motivo_parada:
        print(f"La prueba se detuvo antes de terminar: {motivo_parada}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
