"""Búsqueda persistente de DevAssist sobre las fuentes aprobadas por el ADR-002.

- ``buscar(pregunta, k)``: configuración ganadora de la práctica 6 (semántica con
  ``embeddinggemma`` sobre trozos por secciones) en una colección Chroma persistente,
  con filtros por documento, sección y metadatos del front matter.
- ``comparar()``: reproduce la tabla de ``docs/comparativa_busqueda.md``.

    python rag/busqueda.py            # tabla comparativa + detalle de fallos
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import chromadb

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROYECTO))
import entorno  # noqa: E402,F401

from comun import llm  # noqa: E402
from comun.documentos import Documento, Trozo, cargar_documentos, trocear_por_secciones  # noqa: E402
from sesion_06_embeddings_busqueda.ejercicios.s06_ej2_busqueda import (  # noqa: E402
    BuscadorBM25,
    BuscadorSemantico,
    fusion_rrf,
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
RUTA_PREGUNTAS = RAIZ_PROYECTO / "evals" / "preguntas_recuperacion.jsonl"

# Colecciones ya sincronizadas en este proceso: evita releer y comparar los
# documentos en cada consulta y respeta los índices creados con trozos propios.
_SINCRONIZADAS: set[tuple[str, str]] = set()


def medir(funcion, *args):
    """``(resultado, segundos)`` de una llamada (como ``medir`` de la sesión 2, sin depender de los ejercicios)."""
    inicio = time.perf_counter()
    return funcion(*args), time.perf_counter() - inicio


# ---------------------------------------------------------------- troceado
def _documentos_devassist() -> list[Documento]:
    return [d for d in cargar_documentos() if d.nombre in FUENTES_RAG]


def _con_codigo(trozo: Trozo, codigo: str | None) -> Trozo:
    """Antepone el código del front matter (``ATL-DES-004``…) al texto indexado.

    El código solo está en la cabecera YAML; sin esto, una pregunta como
    «¿De qué trata ATL-ARQ-005?» no tiene ningún término en común con los trozos.
    """
    if not codigo:
        return trozo
    return Trozo(
        id=trozo.id,
        documento=trozo.documento,
        seccion=trozo.seccion,
        texto=f"Código del documento: {codigo}\n{trozo.texto}",
        metadatos=trozo.metadatos,
    )


def trocear_fijo(documento: Documento, tamano: int = 500, solape: int = 50) -> list[Trozo]:
    """Trozos de ``tamano`` caracteres con ``solape``, sin respetar secciones (opción B del ADR-001)."""
    if tamano <= 0 or solape < 0 or solape >= tamano:
        raise ValueError("tamano > 0 y 0 <= solape < tamano")
    trozos = []
    paso = tamano - solape
    for inicio in range(0, len(documento.texto), paso):
        parte = documento.texto[inicio:inicio + tamano].strip()
        if not parte:
            continue
        trozos.append(Trozo(
            id=f"{Path(documento.nombre).stem}#f{len(trozos)}",
            documento=documento.nombre,
            seccion=f"caracteres {inicio}-{inicio + len(parte)}",
            texto=f"{documento.titulo}\n\n{parte}",
            metadatos={k: v for k, v in documento.metadatos.items() if k in ("codigo", "clasificacion", "version")},
        ))
        if inicio + tamano >= len(documento.texto):
            break
    return trozos


def cargar_trozos_devassist(estrategia: str = "secciones", incluir_codigo: bool = True) -> list[Trozo]:
    """Trozos de las fuentes de DevAssist.

    ``estrategia``: ``"secciones"`` (ADR-001, máx. 1.500 caracteres) o ``"fijo500"``
    (500 caracteres con 50 de solape).
    """
    trozos = []
    for documento in _documentos_devassist():
        if estrategia == "secciones":
            partes = trocear_por_secciones(documento, max_caracteres=1500)
        elif estrategia == "fijo500":
            partes = trocear_fijo(documento, tamano=500, solape=50)
        else:
            raise ValueError(f"estrategia desconocida: {estrategia}")
        codigo = documento.metadatos.get("codigo") if incluir_codigo else None
        trozos.extend(_con_codigo(t, codigo) for t in partes)
    return trozos


# ---------------------------------------------------------------- índice Chroma
def _modelo_embeddings() -> str:
    return "llm-falso" if llm.es_falso() else llm.MODELO_EMBEDDINGS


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
    """Sincroniza la colección con ``trozos`` (por defecto, las fuentes de DevAssist).

    Solo recalcula los embeddings de los trozos nuevos o modificados. La huella
    incluye el modelo de embeddings: si se cambia ``EMBED_MODEL`` (o se indexó con
    el LLM falso de las pruebas), se reindexa en lugar de mezclar vectores.
    """
    coleccion = crear_coleccion(ruta, nombre)
    documentos = trozos if trozos is not None else cargar_trozos_devassist()
    modelo = _modelo_embeddings()
    existentes = coleccion.get(include=["metadatas"])
    ids_deseados = {trozo.id for trozo in documentos}

    ids_obsoletos = set(existentes["ids"]) - ids_deseados
    if ids_obsoletos:
        coleccion.delete(ids=list(ids_obsoletos))

    huellas_existentes = {
        id_: (metadatos or {}).get("contenido_hash")
        for id_, metadatos in zip(existentes["ids"], existentes["metadatas"])
    }
    por_indexar = []
    for trozo in documentos:
        huella = hashlib.sha256(f"{modelo}\n{trozo.texto}".encode("utf-8")).hexdigest()
        metadatos = {
            **trozo.metadatos,
            "documento": trozo.documento,
            "seccion": trozo.seccion,
            "contenido_hash": huella,
            "modelo_embeddings": modelo,
        }
        if huellas_existentes.get(trozo.id) != huella:
            por_indexar.append((trozo, metadatos))

    for inicio in range(0, len(por_indexar), 64):
        grupo = por_indexar[inicio:inicio + 64]
        coleccion.upsert(
            ids=[trozo.id for trozo, _ in grupo],
            documents=[trozo.texto for trozo, _ in grupo],
            embeddings=llm.embeddings([trozo.texto for trozo, _ in grupo]),
            metadatas=[metadatos for _, metadatos in grupo],
        )
    _SINCRONIZADAS.add((str(ruta), nombre))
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
    """Los ``k`` trozos más parecidos a ``pregunta`` (semántica por secciones, ADR-001).

    Filtros: ``documento`` (uno de ``FUENTES_RAG``), ``seccion`` y cualquier
    metadato del front matter, por ejemplo ``metadatos={"codigo": "ATL-DES-004"}``.
    """
    if not isinstance(pregunta, str) or not pregunta.strip():
        raise ValueError("pregunta debe ser una cadena no vacía")
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k debe ser un entero mayor que cero")
    if documento and documento not in FUENTES_RAG:
        raise ValueError("documento fuera del ámbito RAG de DevAssist")

    if (str(ruta), nombre) in _SINCRONIZADAS:
        coleccion = crear_coleccion(ruta, nombre)
    else:
        coleccion = asegurar_indice(ruta, nombre)
    if coleccion.count() == 0:
        return []

    condiciones = []
    if documento:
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

    resultado = coleccion.query(
        query_embeddings=[llm.embeddings([pregunta])[0]],
        n_results=min(k, coincidencias),
        where=filtro,
        include=["documents", "metadatas", "distances"],
    )
    return [
        {
            "id": id_,
            "documento": meta["documento"],
            "seccion": meta["seccion"],
            "similitud": round(1 - distancia, 4),
            "texto": texto,
        }
        for id_, texto, meta, distancia in zip(
            resultado["ids"][0],
            resultado["documents"][0],
            resultado["metadatas"][0],
            resultado["distances"][0],
        )
    ]


# ---------------------------------------------------------------- comparativa
class BuscadorHibrido:
    """BM25 + semántica fusionados con RRF, con ``k_rrf`` configurable.

    Se define aquí, y no en el ejercicio 2 del curso, para poder probar otro ``k``
    de RRF sin modificar el material del curso ni sus pruebas.
    """

    def __init__(
        self,
        lexico: BuscadorBM25,
        semantico: BuscadorSemantico,
        candidatos: int = 20,
        k_rrf: int = 60,
    ) -> None:
        self.lexico, self.semantico = lexico, semantico
        self.candidatos, self.k_rrf = candidatos, k_rrf
        self.por_id = {t.id: t for t in lexico.trozos}

    def buscar(self, consulta: str, k: int = 5) -> list[tuple[Trozo, float]]:
        ranking_lexico = [t.id for t, _ in self.lexico.buscar(consulta, self.candidatos)]
        ranking_semantico = [t.id for t, _ in self.semantico.buscar(consulta, self.candidatos)]
        fusion = fusion_rrf([ranking_lexico, ranking_semantico], k=self.k_rrf)
        return [(self.por_id[id_], puntuacion) for id_, puntuacion in fusion[:k]]


def cargar_preguntas(ruta: Path = RUTA_PREGUNTAS) -> list[dict]:
    return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines() if linea.strip()]


def comparar(repeticiones: int = 3, k: int = 3) -> str:
    """Mide cada configuración con Hit@1, Hit@3, MRR@3 y latencia (``medir`` de la sesión 2).

    Devuelve en Markdown la tabla, la posición del documento correcto en cada fallo
    y la similitud máxima de las preguntas sin fuente.
    """
    todas = cargar_preguntas()
    preguntas = [p for p in todas if p.get("fuente")]
    sin_fuente = [p for p in todas if not p.get("fuente")]

    secciones = cargar_trozos_devassist("secciones")
    secciones_sin_codigo = cargar_trozos_devassist("secciones", incluir_codigo=False)
    fijo500 = cargar_trozos_devassist("fijo500")

    bm25 = BuscadorBM25(secciones)
    semantico = BuscadorSemantico(secciones)
    configuraciones = [
        ("BM25 (secciones)", bm25),
        ("Semántica `embeddinggemma` (secciones)", semantico),
        ("Híbrida RRF k=60 (secciones)", BuscadorHibrido(bm25, semantico)),
        ("Semántica con trozos fijos de 500 caracteres", BuscadorSemantico(fijo500)),
        ("Variante: híbrida RRF k=10 (secciones)", BuscadorHibrido(bm25, semantico, k_rrf=10)),
        ("Control: semántica por secciones sin código en el texto", BuscadorSemantico(secciones_sin_codigo)),
    ]

    filas, detalle = [], []
    for nombre, buscador in configuraciones:
        buscador.buscar("calentamiento", k)  # la primera llamada al servidor es más lenta
        hit1 = hit3 = suma_rr = 0.0
        fallos, tiempos = [], []
        for pregunta in preguntas:
            for _ in range(repeticiones):
                resultados, segundos = medir(buscador.buscar, pregunta["pregunta"], k)
                tiempos.append(segundos)
            documentos = [trozo.documento for trozo, _ in resultados]
            if pregunta["fuente"] in documentos:
                posicion = documentos.index(pregunta["fuente"]) + 1
                hit1 += posicion == 1
                hit3 += 1
                suma_rr += 1 / posicion
            else:
                posicion = None
            if posicion != 1:
                fallos.append(pregunta["id"] if posicion is None else f"{pregunta['id']} (p{posicion})")
                detalle.append(
                    f"| {nombre} | {pregunta['id']} | {pregunta['tipo']} | "
                    f"{posicion or f'>{k}'} | {' · '.join(t.referencia for t, _ in resultados)} |"
                )
        n = len(preguntas)
        filas.append(
            f"| {nombre} | {hit1 / n:.3f} | {hit3 / n:.3f} | {suma_rr / n:.3f} "
            f"| {', '.join(fallos) or '—'} | {1000 * sum(tiempos) / len(tiempos):.1f} ms |"
        )

    similitudes_con = [semantico.buscar(p["pregunta"], 1)[0][1] for p in preguntas]
    similitudes_sin = [
        f"{p['id']}: {semantico.buscar(p['pregunta'], 1)[0][1]:.3f} ({semantico.buscar(p['pregunta'], 1)[0][0].referencia})"
        for p in sin_fuente
    ]
    return "\n".join([
        f"Modelo de embeddings: {_modelo_embeddings()} · {len(preguntas)} preguntas con fuente · "
        f"{len(secciones)} trozos por secciones · {len(fijo500)} trozos de 500 caracteres",
        "",
        "| Configuración | Hit@1 | Hit@3 | MRR@3 | Fallos (pN = posición del documento correcto) | Latencia media |",
        "|---|---:|---:|---:|---|---:|",
        *filas,
        "",
        "| Configuración | Pregunta | Tipo | Posición | Top-3 recuperado |",
        "|---|---|---|---|---|",
        *detalle,
        "",
        f"Similitud top-1 de las preguntas con fuente (semántica): mín. {min(similitudes_con):.3f}, "
        f"media {sum(similitudes_con) / len(similitudes_con):.3f}",
        "Similitud top-1 de las preguntas sin fuente: " + "; ".join(similitudes_sin),
    ])


if __name__ == "__main__":
    print(comparar())
