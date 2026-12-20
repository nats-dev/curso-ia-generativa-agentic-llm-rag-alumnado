"""Pruebas del pipeline documental de DevAssist (práctica 12). Usan el LLM falso: no necesitan modelo.

    pytest equipos/e1_devassist/documental -q
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from comun import llm
from equipos.e1_devassist.documental import analisis, generar, validacion

REDACCION_FALSA = {
    "resumen": "El fichero tiene incumplimientos de las §4 y §5 y sus pruebas de caracterización pasan.",
    "explicacion_incumplimientos": "Los importes usan float (§4) y hay print en la línea 12.",
    "explicacion_pruebas": "Las pruebas fijan el comportamiento actual y pasan.",
    "explicacion_refactorizacion": "Primero las pruebas en verde; después Decimal, logging, tipos y nombres.",
}
JUICIO_FALSO = {"fidelidad": 2, "cobertura": 2, "pruebas": 2, "refactorizacion": 1, "claridad": 2,
                "motivos": ["No menciona el orden completo."]}


@pytest.fixture(scope="module")
def generado(tmp_path_factory: pytest.TempPathFactory) -> tuple[str, dict]:
    """Informe de tarifas/calculo.py generado una vez con el LLM falso en una carpeta temporal."""
    llm.usar_llm_falso([json.dumps(REDACCION_FALSA, ensure_ascii=False)])
    carpeta = tmp_path_factory.mktemp("salidas")
    registro = generar.generar("tarifas/calculo.py", carpeta=carpeta)
    llm.usar_llm_real()
    return registro["texto"], registro


# ---------------------------------------------------------------- análisis determinista
def test_incumplimientos_salen_de_comprobar_estilo_con_su_seccion() -> None:
    codigo = analisis.leer_entrada("tarifas/calculo.py")
    hallazgos = analisis.incumplimientos(codigo)
    de_herramienta = [(h.linea, h.regla) for h in hallazgos if h.herramienta == "comprobar_estilo"]
    # Los nombres de una letra los cuenta la comprobación propia (agrupados por nombre), no comprobar_estilo
    assert de_herramienta == [(p["linea"], p["regla"]) for p in analisis.herr.comprobar_estilo(codigo)
                              if p["regla"] != "nombre_corto"]
    assert {h.regla: h.seccion for h in hallazgos}["print"] == 5
    assert {h.regla: h.seccion for h in hallazgos}["float_importe"] == 4


def test_comprobacion_de_nombres_agrupa_y_respeta_comprensiones() -> None:
    codigo = "def f(x: int) -> list[int]:\n    p = 1\n    p = p + x\n    return [i for i in range(p)]\n"
    problemas = analisis.comprobar_nombres(codigo)
    assert [(p["linea"], p["detalle"]) for p in problemas] == [
        (1, "Nombre de una letra «x»"), (2, "Nombre de una letra «p» (se reasigna en L3)")]


def test_secciones_de_la_guia_se_leen_del_fichero_y_excluyen_el_ejemplo() -> None:
    secciones = analisis.secciones_guia()
    assert list(secciones) == [1, 2, 3, 4, 5, 6, 7]
    assert secciones[4] == "Importes y cálculos monetarios"
    assert analisis.version_guia() == "ATL-DES-004 v3.2"


def test_caracterizacion_usa_calcular_tarifa_y_las_pruebas_pasan() -> None:
    datos = analisis.analizar("tarifas/calculo.py")
    primero = datos.pruebas[0]
    assert primero.fuente.startswith(analisis.F_TARIFA)
    assert primero.esperado == repr(analisis.herr.calcular_tarifa("rigido", 120, 1500, "Nortia", urgente=True))
    assert datos.resultado_pruebas["exito"], datos.resultado_pruebas["salida"]
    assert "== None" not in datos.codigo_pruebas  # las pruebas también cumplen la guía (§1, E711)


def test_entrada_limpia_no_propone_cambios_y_sus_pruebas_pasan() -> None:
    datos = analisis.analizar("documental/entradas/precio_iva.py")
    assert datos.incumplimientos == [] and datos.cambios == []
    assert datos.resultado_pruebas["exito"]
    assert any(c.lanza == "ValueError" for c in datos.pruebas)


def test_cambios_ordenados_por_prioridad() -> None:
    datos = analisis.analizar("documental/entradas/informe_envios.py")
    reglas = [c["regla"] for c in datos.cambios]
    assert reglas[0] == "float_importe" and reglas.index("except_generico") < reglas.index("import_asterisco")


# ---------------------------------------------------------------- generación
def test_documento_tiene_la_estructura_y_las_huellas(generado: tuple[str, dict]) -> None:
    texto, registro = generado
    assert re.findall(r"^## (.+)$", texto, flags=re.M) == generar.SECCIONES_INFORME
    assert registro["huella_prompt"] == generar.huella_prompt() and f"`{generar.huella_prompt()}`" in texto
    assert set(validacion.bloques_redaccion(texto)) == set(generar.BLOQUES_REDACCION)
    assert "$" not in texto.split("```python")[0]  # no queda ningún hueco de la plantilla sin rellenar


def test_el_llm_solo_recibe_datos_y_su_texto_se_normaliza(generado: tuple[str, dict]) -> None:
    texto, _ = generado
    assert REDACCION_FALSA["resumen"] in texto
    assert generar._limpiar("## Título\nTexto\n```python\nx = 1\n```") == "Texto"


def test_si_el_modelo_falla_el_documento_lo_avisa(tmp_path: Path) -> None:
    llm.usar_llm_falso(["esto no es json"] * 5)
    registro = generar.generar("tarifas/descuentos.py", carpeta=tmp_path)
    assert "[Redacción no disponible" in registro["texto"]
    assert (tmp_path / "revision_descuentos.md").exists() and (tmp_path / "revision_descuentos.json").exists()


# ---------------------------------------------------------------- validación
def test_comprobaciones_pasan_en_un_documento_correcto(generado: tuple[str, dict]) -> None:
    texto, registro = generado
    filas = validacion.comprobaciones(texto, registro)
    assert len(filas) >= 4
    assert all(f["ok"] for f in filas), [f for f in filas if not f["ok"]]


@pytest.mark.parametrize("mutacion, detecta", [
    ("borrar_seccion_4", "estructura"),
    ("linea_cambiada", "trazabilidad_lineas"),
    ("fila_borrada", "incumplimientos_completos"),
    ("cifra_inventada", "cifras_redaccion"),
])
def test_cada_error_inyectado_lo_detecta_su_comprobacion(generado: tuple[str, dict], mutacion: str, detecta: str) -> None:
    texto, registro = generado
    filas = validacion.comprobaciones(validacion.MUTACIONES[mutacion](texto), registro, reejecutar=False)
    assert detecta in [f["comprobacion"] for f in filas if not f["ok"]]


def test_juez_estructurado_y_nota_calculada_por_codigo(generado: tuple[str, dict]) -> None:
    texto, registro = generado
    falso = llm.usar_llm_falso([json.dumps(JUICIO_FALSO)])
    juicio = validacion.juzgar(texto, generar.datos_para_llm(validacion._datos_desde(registro)))
    assert juicio.total == 9 and juicio.cumple
    assert "DATOS DE ORIGEN" in falso.recibidos[0][-1]["content"]  # el juez recibe los datos, no solo el informe
    assert validacion.veredicto([{"ok": True}], juicio) == "APTO"
    assert validacion.veredicto([{"ok": False}], juicio) == "REVISIÓN HUMANA"


def test_juez_no_aprueba_si_hay_invenciones() -> None:
    juicio = validacion.JuicioRevision(**(JUICIO_FALSO | {"fidelidad": 0, "refactorizacion": 2}))
    assert juicio.total == 8 and not juicio.cumple


def test_muestra_reproducible() -> None:
    elementos = [f"doc_{i}" for i in range(12)]
    muestra = validacion.muestra_revision(elementos, 20)
    assert muestra == validacion.muestra_revision(elementos, 20) and len(muestra) == 3
    assert muestra == sorted(muestra, key=elementos.index)
    assert validacion.muestra_revision(["a"], 20) == ["a"] and validacion.muestra_revision([], 20) == []


def test_juez_recibe_datos_compactos_y_todos_los_parrafos(generado: tuple[str, dict]) -> None:
    texto, registro = generado
    datos = generar.datos_para_llm(validacion._datos_desde(registro))
    entrada = validacion.entrada_juez(texto, datos)
    assert REDACCION_FALSA["explicacion_pruebas"] in entrada and "incumplimientos_por_regla" in entrada
    assert "```" not in entrada and "| # |" not in entrada  # sin tablas ni código: cabe en la ventana
    assert len(entrada) < 3 * 2800  # ≈ 3000 tokens como mucho, deja sitio a la respuesta en 4096
    sin_pruebas = validacion.entrada_juez(validacion.MUTACIONES["borrar_seccion_4"](texto), datos)
    assert "[pruebas]\n(FALTA ESTE PÁRRAFO)" in sin_pruebas


def test_ventana_detecta_entrada_recortada(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(llm, "es_falso", lambda: False)
    monkeypatch.setattr(llm.ultima_llamada, "tokens_entrada", 2050)
    with pytest.raises(generar.EntradaRecortada):
        generar.comprobar_ventana(17028)  # caso real: el juez de calculo.py solo leyó un tercio
    generar.comprobar_ventana(6274)  # 2089 tokens para 6274 caracteres: entera
