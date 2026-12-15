"""Sesión 6 - Ejercicio 4: base vectorial persistente con Chroma.

    python sesion_06_embeddings_busqueda/ejercicios/s06_ej4_chroma.py
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

import chromadb

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402
from comun.documentos import Trozo  # noqa: E402

RUTA = Path(__file__).resolve().parents[2] / "indices" / "chroma"


def crear_coleccion(ruta: Path | str = RUTA, nombre: str = "atlantica"):
    """Abre (o crea) la colección en disco. Los embeddings los ponemos nosotros con ``llm``,
    así que Chroma no debe tener función de embeddings; la distancia es la del coseno."""
    Path(ruta).mkdir(parents=True, exist_ok=True)
    cliente = chromadb.PersistentClient(path=str(ruta))
    configuracion = {"hnsw": {"space": "cosine"}}
    return cliente.get_or_create_collection(name=nombre, embedding_function=None, configuration=configuracion)


def _por_lotes(trozos: list[Trozo], tamano: int) -> Iterator[list[Trozo]]:
    for inicio in range(0, len(trozos), tamano):
        yield trozos[inicio:inicio + tamano]


def _metadatos(trozo: Trozo) -> dict:
    meta = dict(trozo.metadatos)
    meta.update(documento=trozo.documento, seccion=trozo.seccion)
    return meta


def indexar(coleccion, trozos: list[Trozo], lote: int = 64) -> int:
    """Inserta o reemplaza (``upsert``) los trozos por lotes. Como el id es el del trozo,
    volver a indexar no duplica nada. Devuelve cuántos elementos tiene la colección."""
    for grupo in _por_lotes(trozos, lote):
        textos = [t.texto for t in grupo]
        coleccion.upsert(
            ids=[t.id for t in grupo],
            embeddings=llm.embeddings(textos),
            documents=textos,
            metadatas=[_metadatos(t) for t in grupo],
        )
    return coleccion.count()


def consultar(coleccion, pregunta: str, k: int = 4, documento: str | None = None) -> list[dict]:
    """Los ``k`` trozos más cercanos a la pregunta, opcionalmente solo de un ``documento``.
    Chroma devuelve distancia coseno; la similitud es ``1 - distancia`` (4 decimales)."""
    parametros = {"query_embeddings": llm.embeddings(pregunta), "n_results": k}
    if documento is not None:
        parametros["where"] = {"documento": {"$eq": documento}}
    r = coleccion.query(**parametros)

    resultados = []
    for i, ident in enumerate(r["ids"][0]):
        meta = r["metadatas"][0][i]
        resultados.append({
            "id": ident,
            "documento": meta["documento"],
            "seccion": meta["seccion"],
            "similitud": round(1.0 - r["distances"][0][i], 4),
            "texto": r["documents"][0][i],
        })
    return resultados


if __name__ == "__main__":
    from comun.documentos import cargar_trozos

    coleccion = crear_coleccion()
    total = indexar(coleccion, cargar_trozos())
    print(f"Elementos en la colección: {total}")

    print("\n¿Qué tipos de instancia están permitidos?")
    for r in consultar(coleccion, "¿Qué tipos de instancia están permitidos?", k=3):
        print(f"  {r['similitud']:.4f}  {r['documento']} › {r['seccion']}")

    print("\n¿Cuánto cuesta una máquina? (solo catálogo de módulos)")
    for r in consultar(coleccion, "¿Cuánto cuesta una máquina?", k=2, documento="07_catalogo_modulos_terraform.md"):
        print(f"  {r['similitud']:.4f}  {r['seccion']}")
