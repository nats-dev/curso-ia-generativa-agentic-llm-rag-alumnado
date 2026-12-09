"""Sesión 4 - Ejercicio 2: plantilla de prompt estructurado."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any


@dataclass
class PlantillaPrompt:
    """Prompt de sistema organizado por secciones, con ejemplos few-shot opcionales."""

    rol: str
    objetivo: str
    contexto: str = ""
    instrucciones: list[str] = field(default_factory=list)
    formato: str = ""
    restricciones: list[str] = field(default_factory=list)
    ejemplos: list[tuple[str, str]] = field(default_factory=list)
    version: str = "v1"

    def sistema(self) -> str:
        """Mensaje de sistema con las secciones no vacías, en este orden y con estos títulos:

        ``# Rol``, ``# Objetivo``, ``# Contexto``, ``# Instrucciones``, ``# Formato de salida``, ``# Restricciones``.

        Cada título va en su línea, seguido del contenido. Las instrucciones se numeran
        («1. …», «2. …») y las restricciones van como viñetas («- …»). Las secciones se
        separan con una línea en blanco.
        """
        secciones: list[str] = []

        if self.rol.strip():
            secciones.append(f"# Rol\n{self.rol.strip()}")
        if self.objetivo.strip():
            secciones.append(f"# Objetivo\n{self.objetivo.strip()}")
        if self.contexto.strip():
            secciones.append(f"# Contexto\n{self.contexto.strip()}")
        if self.instrucciones:
            cuerpo_inst = "\n".join(f"{i}. {item}" for i, item in enumerate(self.instrucciones, start=1))
            secciones.append(f"# Instrucciones\n{cuerpo_inst}")
        if self.formato.strip():
            secciones.append(f"# Formato de salida\n{self.formato.strip()}")
        if self.restricciones:
            cuerpo_rest = "\n".join(f"- {item}" for item in self.restricciones)
            secciones.append(f"# Restricciones\n{cuerpo_rest}")

        return "\n\n".join(secciones)

    def mensajes(self, entrada: str) -> list[dict[str, Any]]:
        """Lista de mensajes: el de sistema, después un par ``user``/``assistant`` por ejemplo y,
        al final, la entrada del usuario envuelta en ``<entrada>`` y ``</entrada>`` (en líneas propias)."""
        lista: list[dict[str, Any]] = [
            {"role": "system", "content": self.sistema()}
        ]

        for ejemplo_usuario, ejemplo_asistente in self.ejemplos:
            lista.append({"role": "user", "content": ejemplo_usuario})
            lista.append({"role": "assistant", "content": ejemplo_asistente})

        contenido_final = f"<entrada>\n{entrada}\n</entrada>"
        lista.append({"role": "user", "content": contenido_final})
        return lista

    def huella(self) -> str:
        """Primeros 8 caracteres del SHA-256 del mensaje de sistema más los ejemplos.
        Sirve para saber con qué versión exacta del prompt se obtuvo un resultado."""
        hasher = hashlib.sha256()
        hasher.update(self.sistema().encode("utf-8"))
        for ejemplo_usuario, ejemplo_asistente in self.ejemplos:
            hasher.update(b"\x00")
            hasher.update(ejemplo_usuario.encode("utf-8"))
            hasher.update(b"\x00")
            hasher.update(ejemplo_asistente.encode("utf-8"))
        return hasher.hexdigest()[:8]


def plantilla_infrapilot() -> PlantillaPrompt:
    """Ejemplo completo para el reto R2."""
    return PlantillaPrompt(
        rol="Eres InfraPilot, el asistente de infraestructura de Atlántica Logística.",
        objetivo="Convertir peticiones de entornos en propuestas conformes a la política de infraestructura en la nube.",
        contexto="Región principal eu-south-2. Entornos dev, pre y pro. Etiquetas obligatorias: proyecto, entorno, "
                 "centro_coste y responsable. Buckets siempre privados.",
        instrucciones=["Identifica proyecto, entorno, recursos y centro de coste.",
                       "Si falta información imprescindible, pide aclaración y no propongas nada.",
                       "Comprueba cada recurso contra la política antes de proponerlo."],
        formato="JSON con los campos conforme (bool), modulos (lista), motivo (texto) y preguntas (lista).",
        restricciones=["Nunca propongas recursos públicos ni regiones fuera de la UE.", "Nunca apliques cambios."],
        ejemplos=[("Un bucket público para faro en pro.",
                   '{"conforme": false, "modulos": [], "motivo": "La política prohíbe buckets públicos.", "preguntas": []}')],
    )


if __name__ == "__main__":
    plantilla = plantilla_infrapilot()
    print(plantilla.sistema())
    print("\nHuella:", plantilla.huella())
