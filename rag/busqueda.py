"""Búsqueda semántica persistente con Chroma.

La configuración seleccionada por la comparativa se aplica tanto a la función
``buscar`` como a la colección persistente. Los metadatos permiten acotar la
consulta antes de calcular el top-k.
"""

from __future__ import annotations

import json
import sys
import time
import hashlib
from pathlib import Path
from typing import Callable

import chromadb

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from comun import llm  # noqa: E402
from comun.documentos import Trozo, cargar_trozos  # noqa: E402
from sesion_06_embeddings_busqueda.ejercicios.s06_ej2_busqueda import (  # noqa: E402
    BuscadorBM25,
    BuscadorHibrido,
    BuscadorSemantico,
)
from sesion_06_embeddings_busqueda.ejercicios.s06_ej3_metricas import evaluar  # noqa: E402

RUTA_INDICE = RAIZ / "indices" / "chroma"
NOMBRE_COLECCION = "atlantica_busqueda"

S02_EJERCICIOS = RAIZ / "sesion_02_ia_responsable_genai" / "ejercicios"
sys.path.insert(0, str(S02_EJERCICIOS))
from s02_ej2_primeras_llamadas import medir as medir_sesion_2  # noqa: E402


def crear_coleccion(ruta: Path | str = RUTA_INDICE, nombre: str = NOMBRE_COLECCION):
    cliente = chromadb.PersistentClient(path=str(ruta))
    return cliente.get_or_create_collection(
        name=nombre,
        metadata={"hnsw:space": "cosine"},
        embedding_function=None,
    )


def asegurar_indice(
    ruta: Path | str = RUTA_INDICE,
    nombre: str = NOMBRE_COLECCION,
    trozos: list[Trozo] | None = None,
):
    coleccion = crear_coleccion(ruta, nombre)
    documentos = trozos if trozos is not None else cargar_trozos(max_caracteres=500)
    configuracion = coleccion.metadata or {}
    modelo_embeddings = getattr(llm, "MODELO_EMBEDDINGS", "desconocido")
    modelo_cambio = configuracion.get("embedding_model") not in (None, modelo_embeddings)
    if configuracion.get("chunk_size") != "500" or modelo_cambio:
        coleccion.modify(metadata={
            "chunk_size": "500",
            "embedding_model": modelo_embeddings,
        })

    existentes = coleccion.get(include=["metadatas"])
    ids_existentes = set(existentes["ids"])
    ids_deseados = {trozo.id for trozo in documentos}
    ids_obsoletos = ids_existentes - ids_deseados
    if ids_obsoletos:
        coleccion.delete(ids=list(ids_obsoletos))

    metadatos_existentes = {
        id_: metadatos or {}
        for id_, metadatos in zip(existentes["ids"], existentes["metadatas"])
    }
    por_indexar = []
    for trozo in documentos:
        contenido_hash = hashlib.sha256(trozo.texto.encode("utf-8")).hexdigest()
        metadatos = {
            "documento": trozo.documento,
            "seccion": trozo.seccion,
            "contenido_hash": contenido_hash,
            **trozo.metadatos,
        }
        if (
            modelo_cambio
            or metadatos_existentes.get(trozo.id, {}).get("contenido_hash") != contenido_hash
        ):
            por_indexar.append((trozo, metadatos))

    if por_indexar:
        inicio = 0
        while inicio < len(por_indexar):
            grupo = por_indexar[inicio:inicio + 64]
            vectores = llm.embeddings([trozo.texto for trozo, _ in grupo])
            coleccion.upsert(
                ids=[trozo.id for trozo, _ in grupo],
                documents=[trozo.texto for trozo, _ in grupo],
                embeddings=vectores,
                metadatas=[metadatos for _, metadatos in grupo],
            )
            inicio += len(grupo)
    return coleccion


def _filtro_chroma(
    documento: str | None = None,
    seccion: str | None = None,
    metadatos: dict | None = None,
) -> dict | None:
    if documento is not None and (not isinstance(documento, str) or not documento.strip()):
        raise ValueError("documento debe ser una cadena no vacía")
    if seccion is not None and (not isinstance(seccion, str) or not seccion.strip()):
        raise ValueError("seccion debe ser una cadena no vacía")
    if metadatos is not None:
        if not isinstance(metadatos, dict):
            raise ValueError("metadatos debe ser un diccionario")
        if any(not isinstance(clave, str) or not clave for clave in metadatos):
            raise ValueError("las claves de metadatos deben ser cadenas no vacías")
        if any(valor is None for valor in metadatos.values()):
            raise ValueError("los valores de metadatos no pueden ser None")

    condiciones = []
    if documento:
        condiciones.append({"documento": documento})
    if seccion:
        condiciones.append({"seccion": seccion})
    for clave, valor in (metadatos or {}).items():
        condiciones.append({clave: valor})
    if not condiciones:
        return None
    if len(condiciones) == 1:
        return condiciones[0]
    return {"$and": condiciones}


def buscar(
    pregunta: str,
    k: int = 5,
    *,
    documento: str | None = None,
    seccion: str | None = None,
    metadatos: dict | None = None,
    ruta: Path | str = RUTA_INDICE,
    nombre: str = NOMBRE_COLECCION,
) -> list[dict]:
    """Recupera los k mejores trozos con semántica persistente y filtros opcionales.

    El resultado conserva el texto y los metadatos de fuente necesarios para
    construir citas y auditar qué fragmento sostuvo la respuesta.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k debe ser un entero mayor que cero")
    if not isinstance(pregunta, str) or not pregunta.strip():
        raise ValueError("pregunta debe ser una cadena no vacía")
    coleccion = asegurar_indice(ruta, nombre)
    if coleccion.count() == 0:
        return []
    vector = llm.embeddings([pregunta])[0]
    parametros = {
        "query_embeddings": [vector],
        "n_results": min(k, coleccion.count()),
        "include": ["documents", "metadatas", "distances"],
    }
    filtro = _filtro_chroma(documento, seccion, metadatos)
    coincidencias = coleccion.count()
    if filtro:
        parametros["where"] = filtro
        coincidencias = len(coleccion.get(where=filtro, include=[])["ids"])
        if coincidencias == 0:
            return []

    parametros["n_results"] = min(k, coincidencias)
    resultado = coleccion.query(**parametros)
    salida = []
    for id_, texto, metadatos_resultado, distancia in zip(
        resultado["ids"][0],
        resultado["documents"][0],
        resultado["metadatas"][0],
        resultado["distances"][0],
    ):
        salida.append({
            "id": id_,
            "documento": metadatos_resultado["documento"],
            "seccion": metadatos_resultado["seccion"],
            "similitud": round(1 - distancia, 4),
            "texto": texto,
            "metadatos": metadatos_resultado,
        })
    return salida


def medir(funcion: Callable, *args, repeticiones: int = 3, **kwargs) -> tuple[list, float]:
    """Mide latencia media siguiendo el patrón de la sesión 2."""
    tiempos = []
    resultado = None
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        resultado = funcion(*args, **kwargs)
        tiempos.append(time.perf_counter() - inicio)
    return resultado, sum(tiempos) / len(tiempos)


def comparar() -> str:
    ruta_preguntas = RAIZ / "evals" / "preguntas_recuperacion.jsonl"
    preguntas = []
    with ruta_preguntas.open(encoding="utf-8") as fichero:
        for linea in fichero:
            if linea.strip():
                item = json.loads(linea)
                if item["fuente"]:
                    preguntas.append(item)

    trozos = cargar_trozos()
    bm25 = BuscadorBM25(trozos)
    semantico = BuscadorSemantico(trozos)
    hibrido = BuscadorHibrido(bm25, semantico)

    semantico_500 = BuscadorSemantico(cargar_trozos(max_caracteres=500))
    trozos_500 = semantico_500.trozos
    bm25_500 = BuscadorBM25(trozos_500)
    hibrido_k10 = BuscadorHibrido(bm25_500, semantico_500)

    estrategias = {
        "BM25": bm25,
        "Semántica (embeddinggemma)": semantico,
        "Híbrida RRF k=60": hibrido,
        "Semántica, trozos de 500 caracteres": semantico_500,
        "Híbrida RRF k=10": hibrido_k10,
    }

    filas = []
    for nombre, buscador in estrategias.items():
        def ejecutar(p, k):
            return buscador.buscar(p, k)

        tiempos = []
        for item in preguntas:
            _, segundos_item = medir_sesion_2(ejecutar, item["pregunta"], 3)
            tiempos.append(segundos_item)
        segundos = sum(tiempos) / len(tiempos)
        r1 = evaluar(ejecutar, preguntas, k=1)
        r3 = evaluar(ejecutar, preguntas, k=3)
        filas.append(
            f"| {nombre} | {r1['hit@k']:.3f} | {r3['hit@k']:.3f} | "
            f"{r3['mrr']:.3f} | {len(r3['fallos'])}: {', '.join(r3['fallos']) or '—'} | "
            f"{segundos:.4f} s |"
        )

    tabla = [
        "| Configuración | Hit@1 | Hit@3 | MRR | Fallos | Latencia media |",
        "|---|---:|---:|---:|---|---:|",
        *filas,
    ]
    return "\n".join(tabla)


# Conserva el nombre interno usado por versiones anteriores del laboratorio.
_comparar = comparar


if __name__ == "__main__":
    print(comparar())
