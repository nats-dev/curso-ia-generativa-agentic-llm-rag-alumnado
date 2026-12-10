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
    lineas = texto.split("\n")
    # La cabecera tiene que empezar en la primera línea
    if not lineas or lineas[0].strip() != "---":
        return {}, texto

    # Buscamos la línea "---" que cierra la cabecera
    fin = None
    for i in range(1, len(lineas)):
        if lineas[i].strip() == "---":
            fin = i
            break
    if fin is None:  # cabecera sin cerrar: la tratamos como si no hubiera cabecera
        return {}, texto

    metadatos: dict[str, str] = {}
    for linea in lineas[1:fin]:
        if ":" not in linea:
            continue
        clave, valor = linea.split(":", 1)  # solo el primer «:», el valor puede contener más
        metadatos[clave.strip()] = valor.strip()

    cuerpo = "\n".join(lineas[fin + 1:]).lstrip("\r\n")
    return metadatos, cuerpo


def cargar_documentos(carpeta: Path = CARPETA) -> list[Documento]:
    """Carga los ``.md`` de la carpeta en orden alfabético. El título es el campo ``titulo`` de la
    cabecera; si no existe, el nombre del fichero sin extensión."""
    documentos: list[Documento] = []
    for ruta in sorted(carpeta.glob("*.md")):
        metadatos, cuerpo = leer_front_matter(ruta.read_text(encoding="utf-8"))
        titulo = metadatos.get("titulo") or ruta.stem
        documentos.append(
            Documento(nombre=ruta.name, titulo=titulo, texto=cuerpo, metadatos=metadatos)
        )
    return documentos


def trocear_por_caracteres(texto: str, tamano: int, solape: int) -> list[str]:
    """Trozos de ``tamano`` caracteres; cada uno empieza ``tamano - solape`` caracteres después del anterior.
    El último trozo puede ser más corto. Se descartan trozos vacíos o solo con espacios.
    Lanza ``ValueError`` si ``tamano <= 0``, ``solape < 0`` o ``solape >= tamano``.
    """
    if tamano <= 0:
        raise ValueError("tamano debe ser mayor que 0")
    if solape < 0:
        raise ValueError("solape no puede ser negativo")
    if solape >= tamano:
        raise ValueError("solape debe ser menor que tamano")

    paso = tamano - solape
    trozos: list[str] = []
    inicio = 0
    while inicio < len(texto):
        trozo = texto[inicio:inicio + tamano]
        if trozo.strip():
            trozos.append(trozo)
        if inicio + tamano >= len(texto):  # este trozo ya llega al final del texto
            break
        inicio += paso
    return trozos


def trocear_por_secciones(documento: Documento) -> list[Trozo]:
    """Un trozo por cada sección que empieza con ``## ``.

    - El texto anterior a la primera sección (sin contar la línea del título ``# ``) forma la sección «Introducción», si no está vacío.
    - Cada trozo tiene ``id`` = ``<nombre sin extensión>#<n>`` (n empieza en 0), ``documento`` = nombre del fichero,
      ``seccion`` = título de la sección sin ``## `` y ``texto`` = ``"<titulo del documento> — <seccion>\\n\\n<contenido>"``.
    - El contenido no incluye la línea del título de la sección y no tiene espacios en los extremos.
    - Se omiten las secciones sin contenido.
    """
    secciones: list[tuple[str, list[str]]] = [("Introducción", [])]
    for linea in documento.texto.splitlines():
        if linea.startswith("## "):
            secciones.append((linea[3:].strip(), []))
        elif linea.startswith("# ") and len(secciones) == 1:
            continue  # línea del título del documento: no forma parte de la introducción
        else:
            secciones[-1][1].append(linea)

    # 2. Crear un Trozo por cada sección con contenido
    base = Path(documento.nombre).stem
    trozos: list[Trozo] = []
    for seccion, lineas in secciones:
        contenido = "\n".join(lineas).strip()
        if not contenido:
            continue
        trozos.append(
            Trozo(
                id=f"{base}#{len(trozos)}",
                documento=documento.nombre,
                seccion=seccion,
                texto=f"{documento.titulo} — {seccion}\n\n{contenido}",
            )
        )
    return trozos


def estadisticas(textos: list[str]) -> dict[str, float]:
    """``{"n", "media", "minimo", "maximo"}`` de las longitudes en caracteres (media con 1 decimal)."""
    longitudes = [len(t) for t in textos]
    if not longitudes:
        return {"n": 0, "media": 0.0, "minimo": 0, "maximo": 0}
    return {
        "n": len(longitudes),
        "media": round(float(statistics.mean(longitudes)), 1),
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
