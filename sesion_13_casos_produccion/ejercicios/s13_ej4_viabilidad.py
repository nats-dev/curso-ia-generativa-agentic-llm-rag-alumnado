"""Sesión 13 - Ejercicio 4: caso de negocio y viabilidad de una solución de IA."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class CasoNegocio:
    nombre: str
    horas_ahorradas_mes: float      # horas de trabajo que se ahorran al mes (ya descontada la revisión humana)
    coste_hora: float               # € por hora de la persona que hace hoy el trabajo
    coste_implantacion: float       # € de una vez (desarrollo, integración, formación)
    coste_operacion_mes: float      # € al mes (infraestructura, mantenimiento, supervisión)
    riesgo: int                     # 1 (bajo) a 5 (alto): impacto de un error
    madurez_datos: int              # 1 (no hay datos) a 5 (datos listos y de calidad)


def beneficio_mensual(c: CasoNegocio) -> float:
    """Ahorro (horas × coste hora) menos coste de operación, con 2 decimales."""
    return round(c.horas_ahorradas_mes * c.coste_hora - c.coste_operacion_mes, 2)


def meses_recuperacion(c: CasoNegocio) -> float:
    """Meses para recuperar la implantación (redondeado hacia arriba a 1 decimal). ``math.inf`` si el beneficio ≤ 0."""
    beneficio = beneficio_mensual(c)
    if beneficio <= 0:
        return math.inf
    # round(..., 9) evita que un error de coma flotante (8.0000000001) suba una décima de más
    return math.ceil(round(c.coste_implantacion / beneficio * 10, 9)) / 10


def roi_primer_anio(c: CasoNegocio) -> float:
    """(12 × beneficio mensual − implantación) / implantación × 100, con 1 decimal."""
    return round((12 * beneficio_mensual(c) - c.coste_implantacion) / c.coste_implantacion * 100, 1)


def recomendacion(c: CasoNegocio) -> str:
    """«Adelante» si recupera en ≤ 12 meses, riesgo ≤ 3 y madurez ≥ 3; «Piloto acotado» si recupera en ≤ 24 meses
    y madurez ≥ 2; «No recomendado» en otro caso."""
    meses = meses_recuperacion(c)
    if meses <= 12 and c.riesgo <= 3 and c.madurez_datos >= 3:
        return "Adelante"
    if meses <= 24 and c.madurez_datos >= 2:
        return "Piloto acotado"
    return "No recomendado"


def resumen(c: CasoNegocio) -> str:
    meses = meses_recuperacion(c)
    return (f"{c.nombre}: beneficio {beneficio_mensual(c)} €/mes · recuperación "
            f"{'nunca' if math.isinf(meses) else f'{meses} meses'} · ROI año 1 {roi_primer_anio(c)} % · {recomendacion(c)}")


if __name__ == "__main__":
    # Informe semanal de PMO Copilot: 119 min ahorrados × 4 semanas × 6 jefes de proyecto, 45 €/h.
    pmo = CasoNegocio("PMO Copilot", 119 / 60 * 4 * 6, 45, 18_000, 250, riesgo=2, madurez_datos=4)
    print(resumen(pmo))

    # Nuestro reto, DevAssist. Tiempos del mapa AS-IS/TO-BE de la sesión 11: 108 min por revisión hoy y 26 con
    # DevAssist (los 26 ya incluyen los 16 min de controles humanos), así que se ahorran 82 min por revisión.
    # SUPUESTOS del equipo (no hay datos reales de volumen ni de costes): 10 revisiones a la semana, 45 €/h,
    # 18 000 € de implantación y 250 €/mes de operación, como en el ejemplo de PMO Copilot.
    # Riesgo 2: una persona aprueba la ejecución y valida antes de publicar. Madurez 4: guía de estilo y código ya existen.
    devassist = CasoNegocio("DevAssist", (108 - 26) / 60 * 10 * 4, 45, 18_000, 250, riesgo=2, madurez_datos=4)
    print(resumen(devassist))
    # Sensibilidad: con solo 3 revisiones a la semana
    print(resumen(CasoNegocio("DevAssist (3 revisiones/semana)", (108 - 26) / 60 * 3 * 4, 45, 18_000, 250,
                              riesgo=2, madurez_datos=4)))
