"""Pruebas de la ingesta incremental de DevAssist (LLM falso, sin servidor)."""

from __future__ import annotations

from pathlib import Path

import entorno  # noqa: F401
from rag.busqueda import buscar
from rag.ingesta import PipelineIngesta, clasificar_cambios


def escribir(carpeta: Path, nombre: str, codigo: str, secciones: list[str]) -> None:
    cuerpo = "\n\n".join(f"## {s}\n\nContenido de {s}." for s in secciones)
    (carpeta / nombre).write_text(f"---\ntitulo: {nombre}\ncodigo: {codigo}\n---\n\n# {nombre}\n\n{cuerpo}\n",
                                  encoding="utf-8")


def test_clasificar_cambios():
    assert clasificar_cambios({"a": "1", "b": "X", "d": "4"}, {"a": "1", "b": "2", "c": "3"}) == {
        "nuevos": ["d"], "modificados": ["b"], "eliminados": ["c"], "sin_cambios": ["a"]}


def test_ingesta_incremental(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    escribir(docs, "a.md", "ATL-A-001", ["Uno", "Dos"])
    escribir(docs, "b.md", "ATL-B-002", ["Tres"])
    escribir(docs, "fuera.md", "ATL-X-999", ["Ajeno"])  # no es fuente de DevAssist
    pipeline = PipelineIngesta(tmp_path / "indice", "prueba", fuentes=["a.md", "b.md"])

    primera = pipeline.procesar(docs)
    assert (primera["nuevos"], primera["trozos_indexados"], primera["total"]) == (2, 3, 3)
    assert pipeline.procesar(docs)["trozos_indexados"] == 0  # segunda ejecución: nada cambia

    escribir(docs, "a.md", "ATL-A-001", ["Uno"])  # pierde una sección
    (docs / "b.md").unlink()
    informe = pipeline.procesar(docs)
    assert {k: informe[k] for k in ("nuevos", "modificados", "eliminados", "sin_cambios", "trozos_indexados", "total")} \
        == {"nuevos": 0, "modificados": 1, "eliminados": 1, "sin_cambios": 0, "trozos_indexados": 1, "total": 1}

    trozo = pipeline.coleccion.get(include=["documents", "metadatas"])
    assert trozo["documents"][0].startswith("Código del documento: ATL-A-001")  # configuración ganadora
    assert trozo["metadatas"][0]["documento"] == "a.md"


def test_reindexa_si_se_borra_la_coleccion(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    escribir(docs, "a.md", "ATL-A-001", ["Uno"])
    pipeline = PipelineIngesta(tmp_path / "indice", "prueba", fuentes=None)
    pipeline.procesar(docs)
    pipeline.coleccion.delete(where={"documento": "a.md"})  # índice perdido, manifiesto intacto
    assert pipeline.procesar(docs)["trozos_indexados"] == 1


def test_buscar_reutiliza_el_indice_de_la_ingesta(tmp_path: Path, monkeypatch):
    """Ingesta de las 5 fuentes reales; después buscar() no debe recalcular ningún trozo."""
    from comun import llm

    pipeline = PipelineIngesta(tmp_path / "indice", "prueba")
    informe = pipeline.procesar()
    assert informe["nuevos"] == 5 and informe["total"] > 0

    vector = llm.embeddings
    llamadas: list[int] = []

    def contar(textos, *a, **k):
        textos = [textos] if isinstance(textos, str) else list(textos)
        llamadas.append(len(textos))
        return vector(textos, *a, **k)

    monkeypatch.setattr(llm, "embeddings", contar)
    resultados = buscar("¿Puedo usar float para importes?", k=1, ruta=tmp_path / "indice", nombre="prueba")
    assert llamadas == [1]  # solo el embedding de la pregunta
    assert resultados[0]["documento"] in pipeline.fuentes
