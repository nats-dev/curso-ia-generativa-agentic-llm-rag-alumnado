"""Búsqueda persistente de DevAssist sobre las fuentes aprobadas por el ADR-002."""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import chromadb

S02_EJERCICIOS = Path(__file__).resolve().parents[3] / "sesion_02_ia_responsable_genai" / "ejercicios"
sys.path.insert(0, str(S02_EJERCICIOS))
from s02_ej2_primeras_llamadas import medir as medir_sesion_2  # noqa: E402

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROYECTO))
import entorno  # noqa: E402,F401

from comun import DATOS, llm  # noqa: E402
from comun.documentos import Trozo, cargar_documentos, trocear_por_secciones  # noqa: E402
from sesion_06_embeddings_busqueda.ejercicios.s06_ej2_busqueda import (  # noqa: E402
    BuscadorBM25,
    BuscadorHibrido,
    BuscadorSemantico,
)

FUENTES_RAG = [
    "02_politica_seguridad_informacion.md",
    "03_politica_uso_ia.md",
    "04_guia_estilo_python.md",
    "05_arquitectura_referencia.md",
    "08_procedimiento_gestion_cambios.md",
]
RUTA_INDICE = RAIZ_PROYECTO / "indices" / "chroma"
NOMBRE_COLECCION = "devassist_busqueda"


def cargar_trozos_devassist(max_caracteres: int = 1500) -> list[Trozo]:
    documentos = [
        documento
        for documento in cargar_documentos()
        if documento.nombre in FUENTES_RAG
    ]
    trozos = []
    for documento in documentos:
        codigo = documento.metadatos.get("codigo")
        for trozo in trocear_por_secciones(documento, max_caracteres=max_caracteres):
            texto = trozo.texto
            if codigo:
                texto = f"Código del documento: {codigo}\n\n{texto}"
            trozos.append(Trozo(
                id=trozo.id,
                documento=trozo.documento,
                seccion=trozo.seccion,
                texto=texto,
                metadatos=trozo.metadatos,
            ))
    return trozos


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
    documentos = trozos if trozos is not None else cargar_trozos_devassist()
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
        hash_texto = hashlib.sha256(trozo.texto.encode("utf-8")).hexdigest()
        metadatos = {
            "documento": trozo.documento,
            "seccion": trozo.seccion,
            "contenido_hash": hash_texto,
            **trozo.metadatos,
        }
        if metadatos_existentes.get(trozo.id, {}).get("contenido_hash") != hash_texto:
            por_indexar.append((trozo, metadatos))

    for inicio in range(0, len(por_indexar), 64):
        grupo = por_indexar[inicio:inicio + 64]
        vectores = llm.embeddings([trozo.texto for trozo, _ in grupo])
        coleccion.upsert(
            ids=[trozo.id for trozo, _ in grupo],
            documents=[trozo.texto for trozo, _ in grupo],
            embeddings=vectores,
            metadatas=[metadatos for _, metadatos in grupo],
        )
    return coleccion


def buscar(
    pregunta: str,
    k: int = 3,
    *,
    documento: str | None = None,
    seccion: str | None = None,
    metadatos: dict | None = None,
    ruta: Path | str = RUTA_INDICE,
    nombre: str = NOMBRE_COLECCION,
) -> list[dict]:
    if not isinstance(pregunta, str) or not pregunta.strip():
        raise ValueError("pregunta debe ser una cadena no vacía")
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k debe ser un entero mayor que cero")

    coleccion = asegurar_indice(ruta, nombre)
    if coleccion.count() == 0:
        return []

    condiciones = []
    if documento:
        if documento not in FUENTES_RAG:
            raise ValueError("documento fuera del ámbito RAG de DevAssist")
        condiciones.append({"documento": documento})
    if seccion:
        condiciones.append({"seccion": seccion})
    for clave, valor in (metadatos or {}).items():
        condiciones.append({clave: valor})

    filtro = None
    if len(condiciones) == 1:
        filtro = condiciones[0]
    elif condiciones:
        filtro = {"$and": condiciones}

    coincidencias = coleccion.count()
    if filtro:
        coincidencias = len(coleccion.get(where=filtro, include=[])["ids"])
        if coincidencias == 0:
            return []

    vector = llm.embeddings([pregunta])[0]
    resultado = coleccion.query(
        query_embeddings=[vector],
        n_results=min(k, coincidencias),
        where=filtro,
        include=["documents", "metadatas", "distances"],
    )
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
        })
    return salida


def comparar() -> str:
    ruta = RAIZ_PROYECTO / "evals" / "preguntas_recuperacion.jsonl"
    preguntas = [
        json.loads(linea)
        for linea in ruta.read_text(encoding="utf-8").splitlines()
        if linea.strip() and json.loads(linea).get("fuente")
    ]
    secciones = cargar_trozos_devassist()
    secciones_500 = cargar_trozos_devassist(max_caracteres=500)

    bm25 = BuscadorBM25(secciones)
    semantico = BuscadorSemantico(secciones)
    hibrido = BuscadorHibrido(bm25, semantico)
    semantico_500 = BuscadorSemantico(secciones_500)
    hibrido_500 = BuscadorHibrido(
        BuscadorBM25(secciones_500),
        semantico_500,
        k_rrf=10,
    )

    estrategias = [
        ("BM25", bm25),
        ("Semántica por secciones", semantico),
        ("Híbrida RRF k=60", hibrido),
        ("Semántica 500 caracteres", semantico_500),
        ("Híbrida RRF k=10 + 500 caracteres", hibrido_500),
    ]
    filas = []
    for nombre, buscador in estrategias:
        hit1 = hit3 = suma_rr = 0
        fallos = []
        tiempos = []
        for pregunta in preguntas:
            tiempos_item = []
            for _ in range(3):
                resultados, segundos = medir_sesion_2(
                    buscador.buscar,
                    pregunta["pregunta"],
                    3,
                )
                tiempos_item.append(segundos)
            tiempos.append(sum(tiempos_item) / len(tiempos_item))
            documentos = [trozo.documento for trozo, _ in resultados]
            if pregunta["fuente"] in documentos[:1]:
                hit1 += 1
            if pregunta["fuente"] in documentos[:3]:
                hit3 += 1
                suma_rr += 1 / (documentos.index(pregunta["fuente"]) + 1)
            else:
                fallos.append(pregunta["id"])
        filas.append(
            f"| {nombre} | {hit1 / len(preguntas):.3f} | {hit3 / len(preguntas):.3f} "
            f"| {suma_rr / len(preguntas):.3f} | {', '.join(fallos) or '—'} "
            f"| {sum(tiempos) / len(tiempos):.4f} s |"
        )
    return "\n".join([
        "| Configuración | Hit@1 | Hit@3 | MRR | Fallos | Latencia media |",
        "|---|---:|---:|---:|---|---:|",
        *filas,
    ])


if __name__ == "__main__":
    print(comparar())
