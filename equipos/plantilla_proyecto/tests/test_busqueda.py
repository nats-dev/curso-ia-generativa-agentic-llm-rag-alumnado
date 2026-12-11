"""Pruebas de recuperación persistente de DevAssist."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

import entorno  # noqa: F401
from comun.documentos import Trozo
from rag.busqueda import (
    FUENTES_RAG,
    asegurar_indice,
    buscar,
)


@pytest.mark.llm_real
def test_tres_preguntas_reales_recuperan_su_documento(tmp_path: Path):
    if not os.getenv("CURSO_LLM_REAL"):
        pytest.skip("Necesita Ollama real: define CURSO_LLM_REAL=1")

    from comun import llm

    llm.usar_llm_real()
    casos = [
        ("¿Puedo usar números en coma flotante para el precio de un envío?", "04_guia_estilo_python.md"),
        ("¿Cómo organizo las carpetas de un microservicio nuevo?", "05_arquitectura_referencia.md"),
        ("¿Qué longitud máxima se permite en una merge request?", "04_guia_estilo_python.md"),
    ]
    for pregunta, documento in casos:
        resultados = buscar(
            pregunta,
            k=3,
            ruta=tmp_path / "chroma",
        )
        assert documento in [resultado["documento"] for resultado in resultados]


def test_el_conjunto_dorado_es_devassist_y_cubre_los_tipos():
    ruta = Path(__file__).resolve().parents[1] / "evals" / "preguntas_recuperacion.jsonl"
    preguntas = [
        json.loads(linea)
        for linea in ruta.read_text(encoding="utf-8").splitlines()
        if linea.strip()
    ]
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
    assert resultados
    assert {r["documento"] for r in resultados} == {"04_guia_estilo_python.md"}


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
