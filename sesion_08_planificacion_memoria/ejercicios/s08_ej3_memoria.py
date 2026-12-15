"""Sesión 8 - Ejercicio 3: memoria y estado de un agente."""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402


def tokens_aproximados(mensajes: list[dict[str, Any]]) -> int:
    """Estimación rápida: palabras de todos los contenidos × 1,5, redondeado hacia arriba (int)."""
    palabras = sum(len(str(m.get("content") or "").split()) for m in mensajes)
    return math.ceil(palabras * 1.5)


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
        return [self.sistema, *ventana]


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
        partes = []
        if self.resumen:
            partes.append(f"Resumen anterior:\n{self.resumen}\n")
        partes.append("Mensajes a resumir:\n" + "\n".join(f"{m['role']}: {m['content']}" for m in antiguos))
        partes.append("\nEscribe un resumen breve que conserve los datos importantes (nombres, proyectos, "
                      "entornos, cifras y decisiones). No inventes nada.")
        self.resumen = llm.chat("\n".join(partes), sistema="Resumes conversaciones de forma fiel y concisa.",
                                temperatura=0)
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
        return [c for c in self.OBLIGATORIOS if getattr(self, c) in (None, "", [])]

    def actualizar(self, **datos: Any) -> list[str]:
        """Actualiza solo los campos conocidos con valores no vacíos y devuelve los nombres actualizados.
        ``entorno`` solo admite «dev», «pre» o «pro» (si no, ``ValueError``). Los recursos se añaden
        a los existentes sin duplicar."""
        conocidos = {f.name for f in fields(self)}
        actualizados: list[str] = []
        for nombre, valor in datos.items():
            if nombre not in conocidos or valor is None or valor == "" or valor == []:
                continue
            if nombre == "entorno" and valor not in ("dev", "pre", "pro"):
                raise ValueError(f"Entorno no válido: {valor!r} (usa dev, pre o pro)")
            if nombre == "recursos":
                nuevos = [valor] if isinstance(valor, str) else list(valor)
                self.recursos.extend(r for r in dict.fromkeys(nuevos) if r not in self.recursos)
            else:
                setattr(self, nombre, valor)
            actualizados.append(nombre)
        return actualizados

    def como_texto(self) -> str:
        """Resumen para el prompt: «proyecto=faro · entorno=pre · centro_coste=? · recursos=vm_linux, red_base · aprobada=no»."""
        def valor(v: Any) -> str:
            return v if v not in (None, "") else "?"

        recursos = ", ".join(self.recursos) if self.recursos else "?"
        return (f"proyecto={valor(self.proyecto)} · entorno={valor(self.entorno)} · "
                f"centro_coste={valor(self.centro_coste)} · recursos={recursos} · "
                f"aprobada={'sí' if self.aprobada else 'no'}")
