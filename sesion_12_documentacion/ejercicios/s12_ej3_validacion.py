"""Sesión 12 - Ejercicio 3: validación del documento generado (reglas + LLM como juez + muestreo humano).

    python sesion_12_documentacion/ejercicios/s12_ej3_validacion.py
"""

from __future__ import annotations

import random
import re
import sys
from pathlib import Path

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402
from s12_ej2_generacion import SECCIONES  # noqa: E402


class Juicio(BaseModel):
    puntuacion: int = Field(ge=1, le=5, description="1 = inaceptable, 5 = excelente")
    cumple: bool
    motivos: list[str]


def comprobaciones(informe: str, completados: int, comprometidos: int) -> list[dict]:
    """Comprobaciones deterministas. Una fila ``{"comprobacion", "ok", "detalle"}`` por cada una:

    1. «secciones»: las seis ``SECCIONES`` aparecen como títulos ``## `` y en orden.
    2. «semaforo»: los colores de la tabla de semáforo son todos Verde, Ámbar o Rojo.
    3. «cifras»: aparece «<completados> de <comprometidos> puntos».
    4. «resumen_tres_lineas»: la sección 1 tiene exactamente tres líneas no vacías.
    """
    lineas = informe.splitlines()

    def seccion(titulo: str) -> list[str] | None:
        """Líneas entre «## <titulo>» y el siguiente «## » (None si no está)."""
        if f"## {titulo}" not in lineas:
            return None
        inicio = lineas.index(f"## {titulo}") + 1
        fin = next((i for i in range(inicio, len(lineas)) if lineas[i].startswith("## ")), len(lineas))
        return lineas[inicio:fin]

    filas = []

    # 1. Las seis secciones, en orden
    titulos = [l[3:].strip() for l in lineas if l.startswith("## ")]
    restantes = iter(titulos)
    en_orden = all(any(t == s for t in restantes) for s in SECCIONES)  # SECCIONES es subsecuencia de titulos
    faltan = [s for s in SECCIONES if s not in titulos]
    filas.append({"comprobacion": "secciones", "ok": en_orden,
                  "detalle": "Las seis secciones en orden" if en_orden else f"Faltan o desordenadas: {', '.join(faltan) or 'orden'}"})

    # 2. Colores del semáforo
    tabla = seccion(SECCIONES[1]) or []
    colores = [celda.strip() for l in tabla if l.startswith("|") and "---" not in l and "General" not in l
               for celda in l.strip("|").split("|")]
    ok_colores = bool(colores) and all(c in ("Verde", "Ámbar", "Rojo") for c in colores)
    filas.append({"comprobacion": "semaforo", "ok": ok_colores, "detalle": ", ".join(colores) or "Sin tabla de semáforo"})

    # 3. Cifras del sprint
    esperado = f"{completados} de {comprometidos} puntos"
    filas.append({"comprobacion": "cifras", "ok": esperado in informe,
                  "detalle": f"Se espera «{esperado}»"})

    # 4. Resumen de tres líneas
    resumen = [l for l in (seccion(SECCIONES[0]) or []) if l.strip()]
    filas.append({"comprobacion": "resumen_tres_lineas", "ok": len(resumen) == 3,
                  "detalle": f"{len(resumen)} líneas"})
    return filas


RUBRICA = ("Evalúa el informe de estado frente a los datos de origen: (1) todas las cifras coinciden con los datos; "
           "(2) no afirma nada que no esté en los datos; (3) el resumen es claro para un director; "
           "(4) los riesgos que hay que escalar están señalados.")


def juzgar(informe: str, datos_origen: str, rubrica: str = RUBRICA) -> Juicio:
    """LLM como juez con salida estructurada ``Juicio`` (temperatura 0)."""
    return llm.estructurado(
        f"Rúbrica: {rubrica}\n\nDatos de origen:\n{datos_origen}\n\nInforme:\n{informe}",
        Juicio,
        sistema="Eres un revisor estricto de informes. Evalúa solo con la rúbrica y los datos de origen. "
                "Da una puntuación de 1 a 5, indica si cumple y explica los motivos.",
        temperatura=0,
    )


def muestra_revision(elementos: list[str], porcentaje: float, semilla: int = 42, minimo: int = 1) -> list[str]:
    """Muestra aleatoria reproducible para revisión humana: ``max(minimo, ceil(n × porcentaje / 100))`` elementos
    (sin superar n), conservando el orden original."""
    n = len(elementos)
    cantidad = int(-(-(n * porcentaje) // 100))   # ceil(n × porcentaje / 100) sin importar math
    cantidad = min(n, max(minimo, cantidad))
    indices = random.Random(semilla).sample(range(n), cantidad)  # Random propio: no altera el global
    return [elementos[i] for i in sorted(indices)]                # orden original


def informe_validacion(nombre: str, filas: list[dict], juicio: Juicio | None) -> str:
    """Markdown: «## Validación de <nombre>», tabla | Comprobación | Resultado | Detalle | (✅ / ❌) y, si hay juicio,
    «Juez: <puntuación>/5 · cumple: sí|no» seguido de los motivos en viñetas. Termina con «Veredicto: APTO» si todas
    las comprobaciones pasan y el juez (si lo hay) dice que cumple; si no, «Veredicto: REVISIÓN HUMANA»."""
    lineas = [f"## Validación de {nombre}", "", "| Comprobación | Resultado | Detalle |", "|---|---|---|"]
    for f in filas:
        lineas.append(f"| {f['comprobacion']} | {'✅' if f['ok'] else '❌'} | {f['detalle']} |")
    if juicio is not None:
        lineas += ["", f"Juez: {juicio.puntuacion}/5 · cumple: {'sí' if juicio.cumple else 'no'}"]
        lineas += [f"- {m}" for m in juicio.motivos]
    apto = all(f["ok"] for f in filas) and (juicio is None or juicio.cumple)
    lineas += ["", f"Veredicto: {'APTO' if apto else 'REVISIÓN HUMANA'}"]
    return "\n".join(lineas)


if __name__ == "__main__":
    from s12_ej2_generacion import DATOS_EJEMPLO, generar_informe, resumen_con_llm

    informe = generar_informe(DATOS_EJEMPLO, resumen_con_llm(DATOS_EJEMPLO))
    filas = comprobaciones(informe, DATOS_EJEMPLO.completados, DATOS_EJEMPLO.comprometidos)
    juicio = juzgar(informe, repr(DATOS_EJEMPLO))
    print(informe_validacion("informe semanal Faro 2.0", filas, juicio))
    print("\nMuestra para revisión humana (20 % de 12 actas):", muestra_revision([f"acta_{i}" for i in range(12)], 20))
