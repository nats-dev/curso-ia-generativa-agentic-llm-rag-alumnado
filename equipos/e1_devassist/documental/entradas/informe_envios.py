# informe de envios del dia (script de operaciones)
from statistics import *


def total_facturado(envios):
    total = 0.0
    for e in envios:
        total = total + e["importe"]
    print("total facturado", total)
    return round(total, 2)


def ticket_medio(envios):
    try:
        return round(total_facturado(envios) / len(envios), 2)
    except:
        return 0


def envios_urgentes(envios, solo_pendientes=False):
    res = [e for e in envios if e.get("urgente") == True]
    if solo_pendientes == True:
        res = [e for e in res if e["estado"] != "entregado"]
    return len(res)


def mediana_importes(envios):
    return median([e["importe"] for e in envios])
