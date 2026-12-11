"""Prueba de humo de la búsqueda persistente."""

import json
from pathlib import Path

import pytest

from comun.documentos import Trozo
from rag.busqueda import (
    _filtro_chroma,
    asegurar_indice,
    buscar,
    crear_coleccion,
)


def test_conjunto_preguntas_cubre_todos_los_tipos():
    ruta = Path(__file__).resolve().parents[1] / "evals" / "preguntas_recuperacion.jsonl"
    preguntas = [
        json.loads(linea)
        for linea in ruta.read_text(encoding="utf-8").splitlines()
        if linea.strip()
    ]
    assert len(preguntas) >= 15
    tipos = {pregunta["tipo"] for pregunta in preguntas}
    assert tipos == {"palabras_iguales", "parafraseada", "codigo_sigla", "sin_fuente"}
    assert sum(p["tipo"] == "palabras_iguales" for p in preguntas) >= 5
    assert sum(p["tipo"] == "parafraseada" for p in preguntas) >= 5
    assert sum(p["tipo"] == "codigo_sigla" for p in preguntas) >= 3
    assert sum(p["tipo"] == "sin_fuente" for p in preguntas) >= 2
    fuentes = [pregunta["fuente"] for pregunta in preguntas if pregunta["fuente"]]
    assert len(fuentes) >= 13
    assert len({pregunta["id"] for pregunta in preguntas}) == len(preguntas)


def test_validacion_buscar_y_filtros():
    with pytest.raises(ValueError, match="pregunta"):
        buscar("", k=3, ruta=Path("no-usado"))
    with pytest.raises(ValueError, match="entero"):
        buscar("vacaciones", k=0, ruta=Path("no-usado"))
    with pytest.raises(ValueError, match="entero"):
        buscar("vacaciones", k=True, ruta=Path("no-usado"))
    assert _filtro_chroma(documento="doc.md", seccion="Introducción") == {
        "$and": [
            {"documento": "doc.md"},
            {"seccion": "Introducción"},
        ]
    }
    with pytest.raises(ValueError, match="metadatos"):
        _filtro_chroma(metadatos={"clasificacion": None})


def test_indice_se_actualiza_y_no_duplica(tmp_path: Path):
    ruta = tmp_path / "chroma"
    original = Trozo("vacaciones#0", "vacaciones.md", "Introducción", "25 días")
    coleccion = asegurar_indice(ruta, "prueba_actualizacion", [original])
    assert coleccion.count() == 1

    asegurar_indice(ruta, "prueba_actualizacion", [Trozo(
        "vacaciones#0",
        "vacaciones.md",
        "Introducción",
        "25 días laborables",
    )])
    assert coleccion.count() == 1

    coleccion = asegurar_indice(ruta, "prueba_actualizacion", [])
    assert coleccion.count() == 0


def test_busqueda_falsa_y_filtro(tmp_path: Path):
    trozos = [
        Trozo("vac#0", "vacaciones.md", "Vacaciones", "veinticinco días vacaciones portal Ancla"),
        Trozo("cab#0", "cambios.md", "CAB", "Comité de Cambios jueves 10:00"),
        Trozo("py#0", "python.md", "Estilo", "longitud línea Python cien caracteres"),
    ]
    ruta = tmp_path / "chroma"
    asegurar_indice(ruta, "prueba_busqueda", trozos)

    resultados = buscar(
        "¿Cuándo se reúne el Comité de Cambios?",
        k=3,
        documento="08_procedimiento_gestion_cambios.md",
        ruta=ruta,
        nombre="prueba_busqueda",
    )
    assert resultados
    assert {resultado["documento"] for resultado in resultados} == {
        "08_procedimiento_gestion_cambios.md"
    }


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
