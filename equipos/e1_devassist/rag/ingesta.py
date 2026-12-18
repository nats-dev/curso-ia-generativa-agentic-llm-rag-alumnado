"""Ingesta incremental del índice RAG de DevAssist (práctica 7).

Adapta el pipeline del ejercicio 1 de la sesión 7 a las fuentes del reto, con la
configuración ganadora de la sesión 6 (``docs/comparativa_busqueda.md``):

- solo las cinco fuentes aprobadas por el ADR-002 (``FUENTES_RAG``);
- troceado por secciones de máx. 1.500 caracteres (ADR-001);
- código del front matter antepuesto a cada trozo (``ATL-DES-004``…);
- embeddings con el modelo configurado (``embeddinggemma``) en Chroma persistente.

Un manifiesto ``{documento: huella}`` recuerda qué se indexó. En cada ejecución
solo se reprocesan los documentos nuevos o modificados y se borran los eliminados.
La huella incluye el modelo de embeddings: si se cambia ``EMBED_MODEL``, todo se
reindexa en lugar de mezclar vectores de modelos distintos.

Los trozos se guardan con los mismos ids y metadatos que usa ``rag.busqueda``,
así que ``buscar()`` encuentra el índice al día y no vuelve a calcular nada.

    python -m rag.ingesta                 # ingesta incremental
    python -m rag.ingesta --reconstruir   # borra el índice y lo crea de cero
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import sys
from pathlib import Path

# Ejecutable desde la raíz del curso (python -m equipos.e1_devassist...) o desde equipos/e1_devassist/
_DIR_EQUIPO = str(Path(__file__).resolve().parents[1])
if _DIR_EQUIPO not in sys.path:
    sys.path.insert(0, _DIR_EQUIPO)

import entorno  # noqa: F401  (configura sys.path)  # noqa: E402
from comun import llm
from comun.documentos import CARPETA_DOCUMENTOS, Documento, cargar_documentos, trocear_por_secciones
from rag.busqueda import FUENTES_RAG, NOMBRE_COLECCION, RUTA_INDICE, _con_codigo, _modelo_embeddings, crear_coleccion

MAX_CARACTERES = 1500  # ADR-001


def huella(texto: str) -> str:
    """Primeros 16 caracteres del SHA-256 del texto (UTF-8)."""
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def huella_documento(documento: Documento, modelo: str) -> str:
    """Huella del documento para un modelo de embeddings concreto."""
    return huella(f"{modelo}\n{documento.texto}")


def clasificar_cambios(actuales: dict[str, str], manifiesto: dict[str, str]) -> dict[str, list[str]]:
    """Compara ``{nombre: huella}`` actual con el manifiesto de la última ingesta."""
    return {
        "nuevos": sorted(n for n in actuales if n not in manifiesto),
        "modificados": sorted(n for n, h in actuales.items() if n in manifiesto and manifiesto[n] != h),
        "eliminados": sorted(n for n in manifiesto if n not in actuales),
        "sin_cambios": sorted(n for n, h in actuales.items() if manifiesto.get(n) == h),
    }


class PipelineIngesta:
    """Ingesta incremental de las fuentes de DevAssist en la colección que usa ``rag.busqueda``."""

    def __init__(self, ruta_indice: Path | str = RUTA_INDICE, nombre: str = NOMBRE_COLECCION,
                 fuentes: list[str] | None = FUENTES_RAG) -> None:
        self.ruta = Path(ruta_indice)
        self.ruta.mkdir(parents=True, exist_ok=True)
        self.nombre = nombre
        self.fuentes = fuentes  # None = todos los .md de la carpeta (para pruebas)
        self.ruta_manifiesto = self.ruta / f"{nombre}_manifiesto.json"
        self.coleccion = crear_coleccion(self.ruta, nombre)

    # ------------------------------------------------------------ manifiesto
    def leer_manifiesto(self) -> dict[str, str]:
        if not self.ruta_manifiesto.exists():
            return {}
        manifiesto = json.loads(self.ruta_manifiesto.read_text(encoding="utf-8"))
        # Si alguien borró la colección pero no el manifiesto, el manifiesto miente: se reindexa todo.
        return manifiesto if self.coleccion.count() > 0 else {}

    def guardar_manifiesto(self, manifiesto: dict[str, str]) -> None:
        self.ruta_manifiesto.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2, sort_keys=True),
                                        encoding="utf-8")

    # ------------------------------------------------------------ operaciones
    def cargar(self, carpeta: Path | str) -> dict[str, Documento]:
        documentos = cargar_documentos(Path(carpeta))
        return {d.nombre: d for d in documentos if self.fuentes is None or d.nombre in self.fuentes}

    def borrar_documento(self, nombre: str) -> None:
        """Borra todos los trozos del documento (filtro por metadato)."""
        self.coleccion.delete(where={"documento": nombre})

    def indexar_documento(self, documento: Documento, modelo: str) -> int:
        """Trocea, calcula los embeddings en una llamada y hace ``upsert``. Devuelve el n.º de trozos."""
        codigo = documento.metadatos.get("codigo")
        trozos = [_con_codigo(t, codigo) for t in trocear_por_secciones(documento, max_caracteres=MAX_CARACTERES)]
        if not trozos:
            return 0
        firma = huella_documento(documento, modelo)
        self.coleccion.upsert(
            ids=[t.id for t in trozos],
            documents=[t.texto for t in trozos],
            embeddings=llm.embeddings([t.texto for t in trozos]),
            metadatas=[{
                **t.metadatos,
                "documento": t.documento,
                "seccion": t.seccion,
                "huella_documento": firma,
                # Mismo formato que rag.busqueda.asegurar_indice: así buscar() da el índice por bueno.
                "contenido_hash": hashlib.sha256(f"{modelo}\n{t.texto}".encode("utf-8")).hexdigest(),
                "modelo_embeddings": modelo,
            } for t in trozos],
        )
        return len(trozos)

    def procesar(self, carpeta: Path | str = CARPETA_DOCUMENTOS) -> dict:
        """Ingesta incremental. El orden importa: borrar, indexar y, al final, guardar el manifiesto."""
        modelo = _modelo_embeddings()
        documentos = self.cargar(carpeta)
        actuales = {nombre: huella_documento(d, modelo) for nombre, d in documentos.items()}
        cambios = clasificar_cambios(actuales, self.leer_manifiesto())

        # 1) Borrar antes de indexar: un documento que pierde secciones no deja trozos huérfanos.
        for nombre in cambios["modificados"] + cambios["eliminados"]:
            self.borrar_documento(nombre)
        # 2) Indexar nuevos y modificados.
        trozos = sum(self.indexar_documento(documentos[n], modelo) for n in cambios["nuevos"] + cambios["modificados"])
        # 3) El manifiesto se guarda al final: si algo falla antes, la próxima ejecución lo repite.
        self.guardar_manifiesto(actuales)
        return {**{clave: len(lista) for clave, lista in cambios.items()},
                "trozos_indexados": trozos, "total": self.coleccion.count(), "modelo": modelo}

    def reconstruir(self, carpeta: Path | str = CARPETA_DOCUMENTOS) -> dict:
        """Vacía la colección y el manifiesto, y vuelve a indexar todo."""
        ids = self.coleccion.get(include=[])["ids"]
        if ids:
            self.coleccion.delete(ids=ids)
        self.ruta_manifiesto.unlink(missing_ok=True)
        return self.procesar(carpeta)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingesta incremental del índice RAG de DevAssist")
    parser.add_argument("--carpeta", default=str(CARPETA_DOCUMENTOS), help="Carpeta con los documentos .md")
    parser.add_argument("--reconstruir", action="store_true", help="Borra el índice y lo crea de cero")
    args = parser.parse_args()
    pipeline = PipelineIngesta()
    informe = pipeline.reconstruir(args.carpeta) if args.reconstruir else pipeline.procesar(args.carpeta)
    print(json.dumps(informe, ensure_ascii=False))


if __name__ == "__main__":
    main()
