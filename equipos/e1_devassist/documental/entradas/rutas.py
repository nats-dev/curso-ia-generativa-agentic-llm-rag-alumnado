# utilidades de rutas para la planificacion de Faro
import math

VELOCIDAD_MEDIA_KMH = {"furgoneta": 80, "rigido": 70, "trailer": 65, "frigorifico": 65}
HORAS_ENTRE_DESCANSOS = 4.5


def distancia_total(tramos: list[float]) -> float:
    """Suma los kilómetros de todos los tramos de una ruta.

    Args:
        tramos: Kilómetros de cada tramo.

    Returns:
        Kilómetros totales.
    """
    return sum(tramos)


def horas_conduccion(tipo, km):
    if VELOCIDAD_MEDIA_KMH.get(tipo) == None:
        raise ValueError("tipo de vehiculo no valido")
    return round(km / VELOCIDAD_MEDIA_KMH[tipo], 2)


def descansos_obligatorios(horas: float) -> int:
    """Número de descansos de 45 minutos según las horas de conducción.

    Args:
        horas: Horas de conducción.

    Returns:
        Descansos obligatorios.
    """
    return math.floor(horas / HORAS_ENTRE_DESCANSOS)


def resumen_ruta(tipo: str, tramos: list[float]) -> str:
    """Texto breve con la distancia, las horas y los descansos de una ruta."""
    km = distancia_total(tramos)
    h = horas_conduccion(tipo, km)
    return f"Ruta de {km} km en {tipo}: {h} horas de conduccion y {descansos_obligatorios(h)} descansos obligatorios"
