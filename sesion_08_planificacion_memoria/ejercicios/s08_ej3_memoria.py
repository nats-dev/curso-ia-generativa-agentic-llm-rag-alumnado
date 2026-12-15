"""Sesión 8 - Ejercicio 3: memoria y estado de un agente."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

ENTORNOS = ("dev", "pre", "pro")


def tokens_aproximados(mensajes: list[dict[str, Any]]) -> int:
    """Estimación rápida: palabras de todos los contenidos × 1,5, redondeado hacia arriba (int)."""
    total = 0
    for mensaje in mensajes:
        total += len(str(mensaje.get("content") or "").split())
    return (3 * total + 1) // 2  # techo de total × 1,5 sin pasar por float


class MemoriaVentana:
    """Memoria de corto plazo: conserva el mensaje de sistema y los últimos ``max_mensajes`` mensajes."""

    def __init__(self, sistema: str, max_mensajes: int = 6) -> None:
        self.sistema = {"role": "system", "content": sistema}
        self.max_mensajes = max_mensajes
        self.mensajes: list[dict[str, Any]] = []

    def agregar(self, rol: str, contenido: str) -> None:
        self.mensajes.append({"role": rol, "content": contenido})

    def contexto(self) -> list[dict[str, Any]]:
        """Sistema + últimos ``max_mensajes``. Si el primero de la ventana es de rol ``assistant``,
        se descarta para que el contexto empiece siempre por un mensaje del usuario."""
        ventana = self.mensajes[-self.max_mensajes:] if self.max_mensajes > 0 else []
        if ventana and ventana[0]["role"] == "assistant":
            ventana = ventana[1:]
        return [dict(self.sistema), *ventana]


class MemoriaResumen(MemoriaVentana):
    """Cuando el historial supera ``umbral_tokens``, resume con el LLM todo menos los ``conservar`` últimos
    mensajes y guarda el resumen, que se añade al mensaje de sistema."""

    def __init__(self, sistema: str, umbral_tokens: int = 800, conservar: int = 4) -> None:
        super().__init__(sistema, max_mensajes=10_000)
        self.umbral_tokens, self.conservar = umbral_tokens, conservar
        self.resumen = ""

    def compactar(self) -> bool:
        """Si hace falta, resume y recorta. Devuelve True si ha compactado.

        El prompt de resumen incluye el resumen anterior (si lo hay) y los mensajes antiguos
        como líneas «rol: contenido». El nuevo resumen sustituye al anterior.
        """
        if tokens_aproximados(self.mensajes) <= self.umbral_tokens or len(self.mensajes) <= self.conservar:
            return False
        corte = len(self.mensajes) - self.conservar
        antiguos, recientes = self.mensajes[:corte], self.mensajes[corte:]
        historial = "\n".join(f"{m['role']}: {m['content']}" for m in antiguos)
        previo = f"Resumen anterior:\n{self.resumen}\n\n" if self.resumen else ""
        self.resumen = llm.chat(
            f"{previo}Mensajes nuevos:\n{historial}\n\nEscribe el resumen actualizado.",
            sistema=("Resume la conversación en pocas frases. Conserva los datos concretos (nombres, proyecto, "
                     "entorno, recursos, decisiones y lo que falta por saber). No inventes nada."),
            temperatura=0,
        ).strip()
        self.mensajes = recientes
        return True

    def contexto(self) -> list[dict[str, Any]]:
        """Como la ventana, pero con «Resumen de la conversación anterior: …» al final del mensaje de sistema."""
        contexto = super().contexto()
        if self.resumen:
            contexto[0] = {"role": "system",
                           "content": f"{self.sistema['content']}\n\nResumen de la conversación anterior: {self.resumen}"}
        return contexto


@dataclass
class EstadoPeticion:
    """Estado estructurado de una petición de entorno (memoria de trabajo del agente InfraPilot)."""

    proyecto: str | None = None
    entorno: str | None = None
    centro_coste: str | None = None
    recursos: list[str] = field(default_factory=list)
    aprobada: bool = False

    OBLIGATORIOS = ("proyecto", "entorno", "centro_coste", "recursos")

    def faltan(self) -> list[str]:
        """Campos obligatorios vacíos (None, "" o lista vacía), en el orden de ``OBLIGATORIOS``."""
        return [campo for campo in self.OBLIGATORIOS if getattr(self, campo) in (None, "", [])]

    def actualizar(self, **datos: Any) -> list[str]:
        """Actualiza solo los campos conocidos con valores no vacíos y devuelve los nombres actualizados.
        ``entorno`` solo admite «dev», «pre» o «pro» (si no, ``ValueError``). Los recursos se añaden
        a los existentes sin duplicar."""
        actualizados: list[str] = []
        for campo, valor in datos.items():
            if campo not in self.__dataclass_fields__ or valor is None or valor == "" or valor == []:
                continue
            if campo == "entorno" and valor not in ENTORNOS:
                raise ValueError(f"Entorno no válido: {valor!r} (debe ser {', '.join(ENTORNOS)})")
            if campo == "recursos":
                nuevos = [valor] if isinstance(valor, str) else list(valor)
                self.recursos = self.recursos + [r for r in dict.fromkeys(nuevos) if r not in self.recursos]
            else:
                setattr(self, campo, valor)
            actualizados.append(campo)
        return actualizados

    def como_texto(self) -> str:
        """Resumen para el prompt: «proyecto=faro · entorno=pre · centro_coste=? · recursos=vm_linux, red_base · aprobada=no»."""
        return " · ".join([
            f"proyecto={self.proyecto or '?'}",
            f"entorno={self.entorno or '?'}",
            f"centro_coste={self.centro_coste or '?'}",
            f"recursos={', '.join(self.recursos) or '?'}",
            f"aprobada={'sí' if self.aprobada else 'no'}",
        ])
