"""Pruebas de recuperación persistente de DevAssist."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

import entorno  # noqa: F401
from comun import llm
from comun.documentos import Documento, Trozo
from rag.busqueda import (
    FUENTES_RAG,
    asegurar_indice,
    buscar,
    cargar_preguntas,
    cargar_trozos_devassist,
    trocear_fijo,
)


@pytest.mark.llm_real
def test_tres_preguntas_reales_recuperan_su_documento(tmp_path: Path):
    if not os.getenv("CURSO_LLM_REAL"):
        pytest.skip("Necesita Ollama real: define CURSO_LLM_REAL=1")

    from comun import llm

    llm.usar_llm_real()
    # Tres preguntas reales del conjunto: dos parafraseadas que BM25 falla (P07, P09)
    # y una por código del front matter (P14).
    preguntas = {p["id"]: p for p in cargar_preguntas()}
    for id_ in ("P07", "P09", "P14"):
        pregunta = preguntas[id_]
        resultados = buscar(pregunta["pregunta"], k=3, ruta=tmp_path / "chroma")
        assert pregunta["fuente"] in [r["documento"] for r in resultados], id_


def test_el_conjunto_dorado_es_devassist_y_cubre_los_tipos():
    preguntas = cargar_preguntas()
    assert len(preguntas) >= 15
    assert {p["tipo"] for p in preguntas} == {
        "palabras_iguales",
        "parafraseada",
        "codigo_sigla",
        "sin_fuente",
    }
    assert sum(p["tipo"] == "palabras_iguales" for p in preguntas) >= 5
    assert sum(p["tipo"] == "parafraseada" for p in preguntas) >= 5
    assert sum(p["tipo"] == "codigo_sigla" for p in preguntas) >= 3
    assert sum(p["tipo"] == "sin_fuente" for p in preguntas) >= 2
    assert all(p["fuente"] in FUENTES_RAG for p in preguntas if p["fuente"])
    assert len({p["id"] for p in preguntas}) == len(preguntas)


def test_persistencia_sin_duplicados_y_sin_ids_obsoletos(tmp_path: Path):
    trozos = [
        Trozo("guia#0", "04_guia_estilo_python.md", "Tipos", "100 caracteres"),
    ]
    ruta = tmp_path / "chroma"
    coleccion = asegurar_indice(ruta, "prueba_devassist", trozos)
    assert coleccion.count() == 1
    asegurar_indice(ruta, "prueba_devassist", [
        Trozo("guia#0", "04_guia_estilo_python.md", "Tipos", "100 caracteres"),
    ])
    assert coleccion.count() == 1
    asegurar_indice(ruta, "prueba_devassist", [])
    assert coleccion.count() == 0


def test_busqueda_filtra_el_documento_de_devassist(tmp_path: Path):
    trozos = [
        Trozo("guia#0", "04_guia_estilo_python.md", "Tipos", "Decimal redondeo ROUND_HALF_UP"),
        Trozo("ia#0", "03_politica_uso_ia.md", "Herramientas", "Faro-IA plataforma aprobada"),
    ]
    ruta = tmp_path / "chroma"
    asegurar_indice(ruta, "prueba_devassist", trozos)
    resultados = buscar(
        "¿Qué tipo de dato usa Python para importes?",
        k=3,
        documento="04_guia_estilo_python.md",
        ruta=ruta,
        nombre="prueba_devassist",
    )
    assert [r["id"] for r in resultados] == ["guia#0"]


def test_filtro_por_codigo_del_front_matter(tmp_path: Path):
    ruta = tmp_path / "chroma"
    asegurar_indice(ruta, "prueba_devassist", cargar_trozos_devassist())
    resultados = buscar(
        "importes",
        k=5,
        metadatos={"codigo": "ATL-DES-004"},
        ruta=ruta,
        nombre="prueba_devassist",
    )
    assert resultados
    assert {r["documento"] for r in resultados} == {"04_guia_estilo_python.md"}


def test_los_trozos_llevan_el_codigo_del_documento():
    trozos = cargar_trozos_devassist()
    assert {t.documento for t in trozos} == set(FUENTES_RAG)
    assert all(t.texto.startswith("Código del documento: ATL-") for t in trozos)


def test_cambiar_de_modelo_de_embeddings_reindexa(tmp_path: Path, monkeypatch):
    trozos = [Trozo("guia#0", "04_guia_estilo_python.md", "Tipos", "Decimal")]
    ruta = tmp_path / "chroma"
    coleccion = asegurar_indice(ruta, "prueba_devassist", trozos)
    assert coleccion.get()["metadatas"][0]["modelo_embeddings"] == "llm-falso"

    llamadas = []
    monkeypatch.setattr(llm, "es_falso", lambda: False)
    monkeypatch.setattr(llm, "embeddings", lambda textos: llamadas.append(textos) or [[1.0] * 64 for _ in textos])
    asegurar_indice(ruta, "prueba_devassist", trozos)
    assert llamadas == [["Decimal"]]
    assert coleccion.get()["metadatas"][0]["modelo_embeddings"] == llm.MODELO_EMBEDDINGS


def test_hibrido_usa_el_k_de_rrf_configurado():
    from sesion_06_embeddings_busqueda.ejercicios.s06_ej2_busqueda import BuscadorBM25, BuscadorSemantico

    from rag.busqueda import BuscadorHibrido

    trozos = [
        Trozo("t0", "a.md", "A", "decimal importes redondeo"),
        Trozo("t1", "b.md", "B", "merge request aprobación"),
    ]
    bm25, semantico = BuscadorBM25(trozos), BuscadorSemantico(trozos)
    k10 = BuscadorHibrido(bm25, semantico, k_rrf=10).buscar("decimal importes", 2)
    k60 = BuscadorHibrido(bm25, semantico).buscar("decimal importes", 2)
    assert k10[0][0].id == k60[0][0].id == "t0"
    assert k10[0][1] == pytest.approx(2 / 11)  # 1/(10+1) en cada ranking
    assert k60[0][1] == pytest.approx(2 / 61)


def test_troceado_fijo_de_500_caracteres_con_solape():
    documento = Documento("x.md", "X", "a" * 1200, {"codigo": "ATL-X-001"})
    trozos = trocear_fijo(documento, tamano=500, solape=50)
    assert [t.seccion for t in trozos] == ["caracteres 0-500", "caracteres 450-950", "caracteres 900-1200"]
    with pytest.raises(ValueError):
        trocear_fijo(documento, tamano=100, solape=100)


def test_validacion_y_documento_fuera_del_alcance(tmp_path: Path):
    with pytest.raises(ValueError, match="pregunta"):
        buscar("", ruta=tmp_path)
    with pytest.raises(ValueError, match="entero"):
        buscar("Decimal", k=0, ruta=tmp_path)
    with pytest.raises(ValueError, match="fuera del ámbito"):
        buscar(
            "vacaciones",
            documento="11_politica_vacaciones_teletrabajo.md",
            ruta=tmp_path,
        )
