"""Cálculo de precios con IVA para la facturación de Faro."""

import logging
from decimal import ROUND_HALF_UP, Decimal

logger = logging.getLogger(__name__)
IVA_GENERAL = Decimal("0.21")
IVA_REDUCIDO = Decimal("0.10")
CENTIMO = Decimal("0.01")


def precio_con_iva(base: Decimal, tipo_iva: Decimal = IVA_GENERAL) -> Decimal:
    """Calcula el precio con IVA.

    Args:
        base: Importe sin impuestos.
        tipo_iva: Tipo de IVA expresado como fracción.

    Returns:
        Importe con IVA redondeado a 2 decimales.

    Raises:
        ValueError: Si la base es negativa.
    """
    if base < 0:
        raise ValueError("La base no puede ser negativa")
    total = base * (1 + tipo_iva)
    return total.quantize(CENTIMO, rounding=ROUND_HALF_UP)


def cuota_iva(base: Decimal, tipo_iva: Decimal = IVA_GENERAL) -> Decimal:
    """Calcula solo la cuota de IVA de un importe.

    Args:
        base: Importe sin impuestos.
        tipo_iva: Tipo de IVA expresado como fracción.

    Returns:
        Cuota de IVA redondeada a 2 decimales.
    """
    logger.debug("Cuota de IVA calculada con tipo %s", tipo_iva)
    return (base * tipo_iva).quantize(CENTIMO, rounding=ROUND_HALF_UP)
