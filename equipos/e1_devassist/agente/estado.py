"""Estado de trabajo estructurado y memoria de conversación de DevAssist."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def tokens_aproximados(mensajes: list[dict[str, Any]]) -> int:
    """Estimación rápida de tokens: palabras × 1,5 redondeado hacia arriba."""
    palabras = sum(len(str(m.get("content") or "").split()) for m in mensajes)
    return (3 * palabras + 1) // 2


class MemoriaVentana:
    """Memoria de corto plazo: conserva el sistema y los últimos ``max_mensajes`` mensajes."""

    def __init__(self, sistema: str, max_mensajes: int = 6) -> None:
        self.sistema = {"role": "system", "content": sistema}
        self.max_mensajes = max_mensajes
        self.mensajes: list[dict[str, Any]] = []

    def agregar(self, rol: str, contenido: str) -> None:
        self.mensajes.append({"role": rol, "content": contenido})

    def contexto(self) -> list[dict[str, Any]]:
        """Devuelve sistema + últimos mensajes asegurando que no empiece por ``assistant``."""
        ventana = self.mensajes[-self.max_mensajes:] if self.max_mensajes else []
        while ventana and ventana[0].get("role") == "assistant":
            ventana = ventana[1:]
        return [dict(self.sistema), *[dict(m) for m in ventana]]


@dataclass
class EstadoRevision:
    """Memoria de trabajo estructurada del agente DevAssist durante una tarea."""

    fichero_objetivo: str | None = None
    funcion_objetivo: str | None = None
    codigo_leido: str | None = None
    hallazgos_estilo: list[dict[str, Any]] = field(default_factory=list)
    calculos_verificados: list[str] = field(default_factory=list)
    fuentes_consultadas: list[str] = field(default_factory=list)
    pruebas_propuestas: str | None = None
    pruebas_ejecutadas: bool = False
    sintaxis_valida: bool = True
    datos_pendientes: list[str] = field(default_factory=list)

    def registrar_fuente(self, fuente: str) -> None:
        if fuente and fuente not in self.fuentes_consultadas:
            self.fuentes_consultadas.append(fuente)

    def como_texto(self) -> str:
        """Resumen compacto del estado actual para orientar el siguiente paso del agente."""
        fuentes = ", ".join(self.fuentes_consultadas) or "ninguna"
        pendientes = ", ".join(self.datos_pendientes) or "ninguno"
        return (
            f"fichero={self.fichero_objetivo or '?'} · "
            f"funcion={self.funcion_objetivo or '?'} · "
            f"codigo_leido={'sí' if self.codigo_leido else 'no'} · "
            f"hallazgos_estilo={len(self.hallazgos_estilo)} · "
            f"calculos={len(self.calculos_verificados)} · "
            f"pruebas_ejecutadas={'sí' if self.pruebas_ejecutadas else 'no'} · "
            f"fuentes=[{fuentes}] · "
            f"pendientes=[{pendientes}]"
        )