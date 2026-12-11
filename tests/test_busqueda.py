"""Prueba de humo de la búsqueda persistente."""

from pathlib import Path

import pytest

from rag.busqueda import buscar


@pytest.mark.llm_real
def test_tres_preguntas_recuperan_documento_real(tmp_path: Path):
    casos = [
        ("¿Cuántos días de vacaciones tiene una persona?", "11_politica_vacaciones_teletrabajo.md"),
        ("¿Cuándo se reúne el Comité de Cambios?", "08_procedimiento_gestion_cambios.md"),
        ("¿Cuál es la longitud de línea de Python?", "04_guia_estilo_python.md"),
    ]
    for pregunta, documento in casos:
        resultados = buscar(pregunta, k=3, ruta=tmp_path / "chroma")
        assert documento in [resultado["documento"] for resultado in resultados[:3]]


@pytest.mark.llm_real
def test_filtro_por_documento_real(tmp_path: Path):
    resultados = buscar(
        "¿Qué tipo de dato usa Python para importes?",
        k=3,
        documento="04_guia_estilo_python.md",
        ruta=tmp_path / "chroma",
    )
    assert resultados
    assert {resultado["documento"] for resultado in resultados} == {"04_guia_estilo_python.md"}
