"""Sesión 5 - Ejercicio 1: cargar y trocear documentos.

    python sesion_05_rag_arquitectura/ejercicios/s05_ej1_documentos.py
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from pathlib import Path

CARPETA = Path(__file__).resolve().parents[2] / "datos" / "atlantica" / "documentos"


@dataclass
class Documento:
    nombre: str
    titulo: str
    texto: str
    metadatos: dict[str, str] = field(default_factory=dict)


@dataclass
class Trozo:
    id: str
    documento: str
    seccion: str
    texto: str


def leer_front_matter(texto: str) -> tuple[dict[str, str], str]:
    """Separa la cabecera de metadatos del cuerpo.

    La cabecera empieza con una línea ``---`` al principio del texto y termina en la siguiente
    línea ``---``. Cada línea intermedia es ``clave: valor`` (el valor puede contener «:»).
    Devuelve ``(metadatos, cuerpo)``, con el cuerpo sin saltos de línea iniciales.
    Si no hay cabecera, devuelve ``({}, texto)``.
    """
    if not texto.startswith("---"):
        return {}, texto

    lineas = texto.splitlines()
    if not lineas or lineas[0].strip() != "---":
        return {}, texto

    cierre = next((i for i in range(1, len(lineas)) if lineas[i].strip() == "---"), None)
    if cierre is None:
        return {}, texto

    metadatos: dict[str, str] = {}
    for linea in lineas[1:cierre]:
        if ":" not in linea:
            continue
        clave, valor = linea.split(":", 1)
        clave = clave.strip()
        if clave:
            metadatos[clave] = valor.strip()

    cuerpo = "\n".join(lineas[cierre + 1 :])
    cuerpo = cuerpo.lstrip("\r\n")
    return metadatos, cuerpo


def cargar_documentos(carpeta: Path = CARPETA) -> list[Documento]:
    """Carga los ``.md`` de la carpeta en orden alfabético. El título es el campo ``titulo`` de la
    cabecera; si no existe, el nombre del fichero sin extensión."""
    documentos: list[Documento] = []
    for ruta in sorted(carpeta.glob("*.md"), key=lambda item: item.name):
        metadatos, cuerpo = leer_front_matter(ruta.read_text(encoding="utf-8"))
        titulo = metadatos.get("titulo") or ruta.stem
        documentos.append(Documento(ruta.name, titulo, cuerpo, metadatos))
    return documentos


def trocear_por_caracteres(texto: str, tamano: int, solape: int) -> list[str]:
    """Trozos de ``tamano`` caracteres; cada uno empieza ``tamano - solape`` caracteres después del anterior.
    El último trozo puede ser más corto. Se descartan trozos vacíos o solo con espacios.
    Lanza ``ValueError`` si ``tamano <= 0``, ``solape < 0`` o ``solape >= tamano``.
    """
    if tamano <= 0:
        raise ValueError("tamano debe ser mayor que 0")
    if solape < 0 or solape >= tamano:
        raise ValueError("solape debe estar entre 0 y tamano - 1")

    trozos: list[str] = []
    avance = tamano - solape
    for inicio in range(0, len(texto), avance):
        trozo = texto[inicio : inicio + tamano]
        if trozo.strip():
            trozos.append(trozo)
        if inicio + tamano >= len(texto):
            break
    return trozos


def trocear_por_secciones(documento: Documento) -> list[Trozo]:
    """Un trozo por cada sección que empieza con ``## ``.

    - El texto anterior a la primera sección (sin contar la línea del título ``# ``) forma la sección «Introducción», si no está vacío.
    - Cada trozo tiene ``id`` = ``<nombre sin extensión>#<n>`` (n empieza en 0), ``documento`` = nombre del fichero,
      ``seccion`` = título de la sección sin ``## `` y ``texto`` = ``"<titulo del documento> — <seccion>\\n\\n<contenido>"``.
    - El contenido no incluye la línea del título de la sección y no tiene espacios en los extremos.
    - Se omiten las secciones sin contenido.
    """
    lineas = documento.texto.splitlines()

    primera_seccion = next((i for i, linea in enumerate(lineas) if linea.startswith("## ")), None)
    trozos: list[Trozo] = []

    def añadir(seccion: str, contenido: str) -> None:
        contenido = contenido.strip()
        if not contenido:
            return
        numero = len(trozos)
        nombre = documento.nombre.rsplit(".", 1)[0]
        trozos.append(
            Trozo(
                id=f"{nombre}#{numero}",
                documento=documento.nombre,
                seccion=seccion,
                texto=f"{documento.titulo} — {seccion}\n\n{contenido}",
            )
        )

    if primera_seccion is not None:
        inicio_intro = 0
        if lineas and lineas[0].startswith("# ") and not lineas[0].startswith("## "):
            inicio_intro = 1
        contenido_intro = "\n".join(lineas[inicio_intro:primera_seccion]).strip()
        if contenido_intro:
            añadir("Introducción", contenido_intro)

        for i, linea in enumerate(lineas):
            if not linea.startswith("## "):
                continue
            siguiente = next((j for j in range(i + 1, len(lineas)) if lineas[j].startswith("## ")), len(lineas))
            añadir(linea[3:].strip(), "\n".join(lineas[i + 1 : siguiente]))
    else:
        inicio = 1 if lineas and lineas[0].startswith("# ") and not lineas[0].startswith("## ") else 0
        contenido = "\n".join(lineas[inicio:]).strip()
        if contenido:
            añadir("Introducción", contenido)

    return trozos


def estadisticas(textos: list[str]) -> dict[str, float]:
    """``{"n", "media", "minimo", "maximo"}`` de las longitudes en caracteres (media con 1 decimal)."""
    if not textos:
        return {"n": 0, "media": 0.0, "minimo": 0, "maximo": 0}
    longitudes = [len(texto) for texto in textos]
    return {
        "n": len(longitudes),
        "media": round(statistics.mean(longitudes), 1),
        "minimo": min(longitudes),
        "maximo": max(longitudes),
    }


if __name__ == "__main__":
    documentos = cargar_documentos()
    por_secciones = [t.texto for d in documentos for t in trocear_por_secciones(d)]
    por_caracteres = [t for d in documentos for t in trocear_por_caracteres(d.texto, 800, 100)]
    print(f"{len(documentos)} documentos")
    print("Por secciones:   ", estadisticas(por_secciones))
    print("Por caracteres:  ", estadisticas(por_caracteres))
    print("\nEjemplo de trozo por secciones:\n", por_secciones[5][:400])
    print("\nEjemplo de trozo por caracteres:\n", por_caracteres[5][:400])
