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
    titulos = [linea[3:].strip() for linea in informe.splitlines() if linea.startswith("## ")]
    en_orden = [t for t in titulos if t in SECCIONES]
    faltan = [s for s in SECCIONES if s not in titulos]
    ok_secciones = not faltan and en_orden == SECCIONES

    filas_semaforo = [linea for linea in _seccion(informe, SECCIONES[1]) if linea.startswith("|")][2:]
    colores = [c.strip() for fila in filas_semaforo for c in fila.strip("|").split("|")]
    raros = [c for c in colores if c not in {"Verde", "Ámbar", "Rojo"}]

    cifra = f"{completados} de {comprometidos} puntos"
    lineas_resumen = [linea for linea in _seccion(informe, SECCIONES[0]) if linea.strip()]

    return [
        {"comprobacion": "secciones", "ok": ok_secciones,
         "detalle": "las seis en orden" if ok_secciones else f"faltan o desordenadas: {', '.join(faltan) or 'orden'}"},
        {"comprobacion": "semaforo", "ok": bool(colores) and not raros,
         "detalle": ", ".join(colores) if not raros else f"colores no válidos: {', '.join(raros)}"},
        {"comprobacion": "cifras", "ok": cifra in informe,
         "detalle": f"«{cifra}» {'aparece' if cifra in informe else 'no aparece'}"},
        {"comprobacion": "resumen_tres_lineas", "ok": len(lineas_resumen) == 3,
         "detalle": f"{len(lineas_resumen)} líneas"},
    ]


def _seccion(informe: str, titulo: str) -> list[str]:
    """Líneas entre el título ``## <titulo>`` y el siguiente título (vacío si no está)."""
    lineas = informe.splitlines()
    try:
        inicio = lineas.index(f"## {titulo}") + 1
    except ValueError:
        return []
    fin = next((i for i in range(inicio, len(lineas)) if lineas[i].startswith("#")), len(lineas))
    return lineas[inicio:fin]


RUBRICA = ("Evalúa el informe de estado frente a los datos de origen: (1) todas las cifras coinciden con los datos; "
           "(2) no afirma nada que no esté en los datos; (3) el resumen es claro para un director; "
           "(4) los riesgos que hay que escalar están señalados.")


def juzgar(informe: str, datos_origen: str, rubrica: str = RUBRICA) -> Juicio:
    """LLM como juez con salida estructurada ``Juicio`` (temperatura 0)."""
    peticion = (f"Rúbrica: {rubrica}\n\nDatos de origen:\n{datos_origen}\n\nInforme que debes evaluar:\n{informe}\n\n"
                "Da una puntuación de 1 a 5, di si cumple la rúbrica y explica los motivos citando lo que falla.")
    return llm.estructurado(peticion, Juicio, temperatura=0,
                            sistema="Eres un revisor estricto de informes de proyecto. Solo das por buena una cifra "
                                    "si coincide con los datos de origen.")


def muestra_revision(elementos: list[str], porcentaje: float, semilla: int = 42, minimo: int = 1) -> list[str]:
    """Muestra aleatoria reproducible para revisión humana: ``max(minimo, ceil(n × porcentaje / 100))`` elementos
    (sin superar n), conservando el orden original."""
    import math

    n = len(elementos)
    tamano = min(n, max(minimo, math.ceil(n * porcentaje / 100)))
    elegidos = sorted(random.Random(semilla).sample(range(n), tamano))
    return [elementos[i] for i in elegidos]


def informe_validacion(nombre: str, filas: list[dict], juicio: Juicio | None) -> str:
    """Markdown: «## Validación de <nombre>», tabla | Comprobación | Resultado | Detalle | (✅ / ❌) y, si hay juicio,
    «Juez: <puntuación>/5 · cumple: sí|no» seguido de los motivos en viñetas. Termina con «Veredicto: APTO» si todas
    las comprobaciones pasan y el juez (si lo hay) dice que cumple; si no, «Veredicto: REVISIÓN HUMANA»."""
    lineas = [f"## Validación de {nombre}", "", "| Comprobación | Resultado | Detalle |", "| --- | --- | --- |"]
    lineas += [f"| {f['comprobacion']} | {'✅' if f['ok'] else '❌'} | {f['detalle']} |" for f in filas]
    if juicio is not None:
        lineas += ["", f"Juez: {juicio.puntuacion}/5 · cumple: {'sí' if juicio.cumple else 'no'}"]
        lineas += [f"- {motivo}" for motivo in juicio.motivos]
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
