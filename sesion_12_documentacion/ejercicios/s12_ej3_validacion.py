"""Sesión 12 - Ejercicio 3: validación del documento generado (reglas + LLM como juez + muestreo humano).

    python sesion_12_documentacion/ejercicios/s12_ej3_validacion.py
"""

from __future__ import annotations

import random
import math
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
    titulos = [linea[3:] for linea in lineas if linea.startswith("## ")]
    posiciones = []
    for seccion in SECCIONES:
        try:
            posiciones.append(titulos.index(seccion))
        except ValueError:
            posiciones.append(-1)
    secciones_ok = all(posicion >= 0 for posicion in posiciones) and posiciones == sorted(posiciones)

    try:
        inicio_semaforo = lineas.index(f"## {SECCIONES[1]}")
        fin_semaforo = lineas.index(f"## {SECCIONES[2]}", inicio_semaforo + 1)
        filas_semaforo = [
            [celda.strip() for celda in fila.strip("|").split("|")]
            for fila in lineas[inicio_semaforo + 1:fin_semaforo]
            if fila.startswith("|")
        ]
        cabecera_ok = bool(filas_semaforo) and filas_semaforo[0] == ["General", "Plazo", "Coste"]
        separador_ok = len(filas_semaforo) > 1 and all(
            celda and set(celda) <= {"-", ":"} and "-" in celda for celda in filas_semaforo[1]
        )
        datos_semaforo = filas_semaforo[2:]
        semaforo_ok = (
            cabecera_ok
            and separador_ok
            and len(datos_semaforo) == 1
            and len(datos_semaforo[0]) == 3
            and all(color in {"Verde", "Ámbar", "Rojo"} for color in datos_semaforo[0])
        )
    except ValueError:
        semaforo_ok = False

    cifras = f"{completados} de {comprometidos} puntos"
    cifras_ok = cifras in informe

    lineas_resumen = []
    try:
        inicio_resumen = lineas.index(f"## {SECCIONES[0]}")
        fin_resumen = lineas.index(f"## {SECCIONES[1]}", inicio_resumen + 1)
        lineas_resumen = [
            linea for linea in lineas[inicio_resumen + 1:fin_resumen] if linea.strip()
        ]
    except ValueError:
        pass
    resumen_ok = len(lineas_resumen) == 3

    return [
        {"comprobacion": "secciones", "ok": secciones_ok, "detalle": "Las seis secciones están presentes y en orden."},
        {"comprobacion": "semaforo", "ok": semaforo_ok, "detalle": "La tabla contiene tres colores válidos."},
        {"comprobacion": "cifras", "ok": cifras_ok, "detalle": f"Se esperaba «{cifras}»."},
        {"comprobacion": "resumen_tres_lineas", "ok": resumen_ok, "detalle": f"Se encontraron {len(lineas_resumen)} líneas no vacías en el resumen."},
    ]


RUBRICA = ("Evalúa el informe de estado frente a los datos de origen: (1) todas las cifras coinciden con los datos; "
           "(2) no afirma nada que no esté en los datos; (3) el resumen es claro para un director; "
           "(4) los riesgos que hay que escalar están señalados.")


def juzgar(informe: str, datos_origen: str, rubrica: str = RUBRICA) -> Juicio:
    """LLM como juez con salida estructurada ``Juicio`` (temperatura 0)."""
    sistema = (
        "Eres un evaluador independiente de informes de estado. Evalúa el informe únicamente frente a los datos "
        "de origen y la rúbrica proporcionados. Devuelve una puntuación de 1 a 5, indica si cumple y explica "
        "los motivos con salida estructurada."
    )
    entrada = f"RÚBRICA:\n{rubrica}\n\nDATOS DE ORIGEN:\n{datos_origen}\n\nINFORME:\n{informe}"
    return llm.estructurado(entrada, Juicio, sistema=sistema, temperatura=0)


def muestra_revision(elementos: list[str], porcentaje: float, semilla: int = 42, minimo: int = 1) -> list[str]:
    """Muestra aleatoria reproducible para revisión humana: ``max(minimo, ceil(n × porcentaje / 100))`` elementos
    (sin superar n), conservando el orden original."""
    cantidad = len(elementos)
    if not cantidad:
        return []
    n_muestra = min(cantidad, max(max(0, minimo), math.ceil(cantidad * porcentaje / 100)))
    indices = sorted(random.Random(semilla).sample(range(cantidad), n_muestra))
    return [elementos[indice] for indice in indices]


def informe_validacion(nombre: str, filas: list[dict], juicio: Juicio | None) -> str:
    """Markdown: «## Validación de <nombre>», tabla | Comprobación | Resultado | Detalle | (✅ / ❌) y, si hay juicio,
    «Juez: <puntuación>/5 · cumple: sí|no» seguido de los motivos en viñetas. Termina con «Veredicto: APTO» si todas
    las comprobaciones pasan y el juez (si lo hay) dice que cumple; si no, «Veredicto: REVISIÓN HUMANA»."""
    lineas = [
        f"## Validación de {nombre}",
        "",
        "| Comprobación | Resultado | Detalle |",
        "| --- | --- | --- |",
    ]
    for fila in filas:
        resultado = "✅" if fila["ok"] else "❌"
        detalle = str(fila["detalle"]).replace("|", r"\|")
        lineas.append(f"| {fila['comprobacion']} | {resultado} | {detalle} |")
    if juicio is not None:
        cumple = "sí" if juicio.cumple else "no"
        lineas.extend(["", f"Juez: {juicio.puntuacion}/5 · cumple: {cumple}"])
        lineas.extend(f"- {motivo}" for motivo in juicio.motivos)
    apto = all(fila["ok"] for fila in filas) and (juicio is None or juicio.cumple)
    lineas.extend(["", f"Veredicto: {'APTO' if apto else 'REVISIÓN HUMANA'}"])
    return "\n".join(lineas)


if __name__ == "__main__":
    from s12_ej2_generacion import DATOS_EJEMPLO, generar_informe, resumen_con_llm

    informe = generar_informe(DATOS_EJEMPLO, resumen_con_llm(DATOS_EJEMPLO))
    filas = comprobaciones(informe, DATOS_EJEMPLO.completados, DATOS_EJEMPLO.comprometidos)
    juicio = juzgar(informe, repr(DATOS_EJEMPLO))
    print(informe_validacion("informe semanal Faro 2.0", filas, juicio))
    print("\nMuestra para revisión humana (20 % de 12 actas):", muestra_revision([f"acta_{i}" for i in range(12)], 20))
