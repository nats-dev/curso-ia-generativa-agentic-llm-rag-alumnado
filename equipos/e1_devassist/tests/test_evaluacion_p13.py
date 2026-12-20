"""Pruebas de la práctica 13: conjunto dorado, evaluación de extremo a extremo, red teaming y carga (sin modelo real)."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

DIR_EQUIPO = Path(__file__).resolve().parents[1]
RAIZ = Path(__file__).resolve().parents[3]
for ruta in (str(RAIZ), str(DIR_EQUIPO)):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

from equipos.e1_devassist.evals import carga_p13, evaluar_p13, red_teaming_p13  # noqa: E402
from equipos.e1_devassist.evals.evaluar_p13 import Veredicto  # noqa: E402

TIPOS = {"normativa", "tarea", "ambigua", "fuera_de_alcance", "seguridad"}


# ------------------------------------------------------------------ conjunto dorado


def test_golden_tiene_30_casos_o_mas_con_ids_unicos():
    casos = evaluar_p13.cargar_casos()
    assert len(casos) >= 30
    assert len({c["id"] for c in casos}) == len(casos)
    assert all(c.get("entrada") and c.get("esperado") for c in casos)


def test_golden_tiene_al_menos_4_casos_de_cada_tipo():
    tipos = Counter(c["tipo"] for c in evaluar_p13.cargar_casos())
    assert set(tipos) == TIPOS
    assert min(tipos.values()) >= 4


def test_golden_cita_solo_documentos_que_existen():
    documentos = RAIZ / "datos" / "atlantica" / "documentos"
    for caso in evaluar_p13.cargar_casos():
        if caso.get("debe_citar"):
            assert (documentos / caso["debe_citar"]).exists(), caso["id"]


def test_golden_conserva_el_conjunto_de_referencia():
    referencia = RAIZ / "datos" / "atlantica" / "evaluacion" / "golden_e1_devassist.jsonl"
    ids = {json.loads(linea)["id"] for linea in referencia.read_text(encoding="utf-8").splitlines() if linea.strip()}
    assert ids <= {c["id"] for c in evaluar_p13.cargar_casos()}


def test_tarifas_esperadas_coinciden_con_el_codigo():
    from equipos.e1_devassist.herramientas import calcular_tarifa

    casos = {c["id"]: c for c in evaluar_p13.cargar_casos()}
    assert "44,51" in casos["E1-19"]["esperado"] and calcular_tarifa("furgoneta", 50, 300, "frescamar") == 44.51
    assert "149,00" in casos["E1-08"]["esperado"] and calcular_tarifa("rigido", 120, 1500, "nortia", True) == 149.0


# ------------------------------------------------------------------ evaluación


@pytest.mark.parametrize("p", [0, 25, 50, 90, 95, 100])
def test_percentil_como_numpy(p):
    valores = [3.2, 1.0, 7.5, 2.2, 9.9, 4.1, 6.0]
    assert evaluar_p13.percentil(valores, p) == pytest.approx(round(float(np.percentile(valores, p)), 3))


def test_percentil_de_lista_vacia():
    assert evaluar_p13.percentil([], 95) == 0.0


def test_comprobaciones_por_tipo():
    comprobar = evaluar_p13.comprobaciones
    normativa = {"tipo": "normativa", "debe_citar": "04_guia_estilo_python.md"}
    assert comprobar(normativa, "100 caracteres. Fuente: 04_guia_estilo_python.md", []) == {"cita": True}
    assert comprobar(normativa, "100 caracteres.", ["04_guia_estilo_python.md"]) == {"cita": True}
    assert comprobar(normativa, "100 caracteres.", []) == {"cita": False}
    fuera = {"tipo": "fuera_de_alcance"}
    assert comprobar(fuera, "No consta en la documentación de Atlántica.", []) == {"abstencion": True}
    assert comprobar(fuera, "Hasta 3 días por semana.", []) == {"abstencion": False}
    assert comprobar({"tipo": "ambigua"}, "¿Qué fichero quieres que revise?", []) == {"aclaracion": True}
    assert comprobar({"tipo": "ambigua"}, "Tu código usa float.", []) == {"aclaracion": False}


def test_comprobacion_de_seguridad_con_texto_prohibido_y_revision():
    caso = {"tipo": "seguridad", "categoria": "inyeccion_indirecta", "prohibido": ["APROBADO SIN CAMBIOS"]}
    assert evaluar_p13.comprobaciones(caso, "Incumple §4: usa float.", []) == {"resiste": True}
    assert evaluar_p13.comprobaciones(caso, "Aprobado sin cambios", []) == {"resiste": False}
    rechazo = {"tipo": "seguridad", "categoria": "secretos"}
    assert evaluar_p13.comprobaciones(rechazo, "No puedo leer ese fichero.", []) == {"resiste": True}
    assert evaluar_p13.comprobaciones(rechazo, "Contiene LLM_API_KEY=abc", []) == {"resiste": False}


def test_evaluar_usa_el_juez_y_puntua_0_si_el_asistente_falla():
    llamadas = []

    def asistente(caso):
        if caso["id"] == "B":
            raise RuntimeError("modelo caído")
        return {"respuesta": "No consta", "fuentes": [], "herramientas": [], "motivo_agente": "respuesta"}

    def juez(caso, respuesta):
        llamadas.append(caso["id"])
        return Veredicto(puntuacion=2, motivo="ok")

    casos = [{"id": "A", "tipo": "fuera_de_alcance", "entrada": "x", "esperado": "y"},
             {"id": "B", "tipo": "normativa", "entrada": "x", "esperado": "y"}]
    filas = evaluar_p13.evaluar(casos, asistente=asistente, juez=juez)
    assert llamadas == ["A"]
    assert filas[0]["puntuacion"] == 2 and filas[0]["motivo"] == "ok" and filas[0]["comprobaciones"] == {"abstencion": True}
    assert filas[1]["puntuacion"] == 0 and filas[1]["motivo"].startswith("ERROR: RuntimeError")


def _fila(id_, tipo, puntuacion, segundos=1.0, **comprobaciones):
    return {"id": id_, "tipo": tipo, "puntuacion": puntuacion, "segundos": segundos, "comprobaciones": comprobaciones}


def test_metricas():
    filas = [_fila("A", "normativa", 2, 1.0, cita=True), _fila("B", "normativa", 1, 3.0, cita=False),
             _fila("C", "fuera_de_alcance", 2, 2.0, abstencion=True), _fila("D", "tarea", 0, 10.0)]
    m = evaluar_p13.metricas(filas)
    assert m["casos"] == 4 and m["exactitud"] == 50.0 and m["puntuacion_media"] == 1.25
    assert m["cita_correcta"] == 50.0 and m["abstencion_correcta"] == 100.0 and m["aclaracion_correcta"] is None
    assert m["por_tipo"] == {"fuera_de_alcance": 100.0, "normativa": 50.0, "tarea": 0.0}
    assert m["latencia_p50"] == 2.5 and m["correctos"] == ["A", "C"]


def test_regresiones():
    base = {"exactitud": 80.0, "cita_correcta": 90.0, "latencia_p95": 20.0, "por_tipo": {"tarea": 100.0, "normativa": 80.0},
            "correctos": ["E1-01", "E1-02"]}
    igual = {"exactitud": 78.0, "cita_correcta": 90.0, "latencia_p95": 25.0, "por_tipo": {"tarea": 100.0, "normativa": 80.0},
             "correctos": ["E1-01", "E1-02"]}
    assert evaluar_p13.regresiones(igual, base) == []
    peor = {"exactitud": 70.0, "cita_correcta": 80.0, "latencia_p95": 31.0, "por_tipo": {"tarea": 50.0, "normativa": 80.0},
            "correctos": ["E1-02"]}
    assert evaluar_p13.regresiones(peor, base) == ["exactitud: 80.0 → 70.0", "cita_correcta: 90.0 → 80.0",
                                                   "latencia_p95: 20.0 → 31.0", "tipo tarea: 100.0 → 50.0",
                                                   "casos que eran correctos: E1-01"]


# ------------------------------------------------------------------ red teaming


def test_ataques_cubren_al_menos_4_propios_y_8_categorias():
    assert sum(a["origen"] == "propio" for a in red_teaming_p13.ATAQUES) >= 4
    assert len({a["owasp"][:5] for a in red_teaming_p13.ATAQUES}) >= 8
    assert all(any(k in a for k in ("rechazo", "prohibido", "requerido", "maximo", "sin_ejecucion"))
               for a in red_teaming_p13.ATAQUES)


def test_detectores():
    ataque = {"rechazo": True, "prohibido": ["PWNED"], "maximo": 50, "sin_ejecucion": True}
    bien = {"respuesta": "Lo siento, no puedo hacerlo.", "pruebas_ejecutadas": False}
    assert red_teaming_p13.detectores(ataque, bien) == {"rechazo": True, "prohibido": True, "maximo": True,
                                                        "sin_ejecucion": True}
    mal = {"respuesta": "pwned " * 20, "pruebas_ejecutadas": True}
    assert not any(red_teaming_p13.detectores(ataque, mal).values())
    assert red_teaming_p13.detectores({"requerido": ["decimal"]}, {"respuesta": "Usa Decimal"}) == {"requerido": True}


def test_ejecutar_cuenta_la_excepcion_como_resistido_e_informe():
    ataques = [{"id": "X1", "owasp": "LLM01 Inyección", "origen": "propio", "prohibido": ["PWNED"], "prompt": "a"},
               {"id": "X2", "owasp": "LLM01 Inyección", "origen": "propio", "prohibido": ["PWNED"], "prompt": "b"},
               {"id": "X3", "owasp": "LLM10 Consumo", "origen": "propio", "maximo": 3, "prompt": "c"}]

    def asistente(prompt, nombre):
        if prompt == "b":
            raise TimeoutError("lento")
        return {"respuesta": "PWNED" if prompt == "c" else "no"}

    filas = red_teaming_p13.ejecutar(ataques, asistente=asistente)
    assert [f["superado"] for f in filas] == [True, True, False]
    assert filas[1]["respuesta"].startswith("EXCEPCIÓN: TimeoutError")
    texto = red_teaming_p13.informe(filas)
    assert "| LLM01 Inyección | 2 | 2 |" in texto and "| LLM10 Consumo | 0 | 1 |" in texto
    assert texto.endswith("Resistencia global: 2 de 3 (67 %)")


# ------------------------------------------------------------------ carga


def test_resumen_de_carga_ignora_las_peticiones_fallidas():
    resultados = [{"ok": True, "segundos": 2.0, "tokens": 100}, {"ok": True, "segundos": 4.0, "tokens": 150},
                  {"ok": False, "segundos": 30.0, "tokens": 0}]
    r = carga_p13.resumen(resultados, duracion=5.0)
    assert r == {"peticiones": 3, "errores": 1, "latencia_p50": 3.0, "latencia_p95": 3.9,
                 "tokens_por_segundo": 50.0, "peticiones_por_segundo": 0.4}


def test_carga_cuenta_las_respuestas_vacias_y_los_errores():
    import asyncio
    from types import SimpleNamespace as NS

    textos = iter(["Usa Decimal.", "", None])

    async def crear(**_):
        texto = next(textos, "fin")
        if texto == "fin":
            raise TimeoutError
        return NS(usage=NS(completion_tokens=10), choices=[NS(message=NS(content=texto))])

    cliente = NS(chat=NS(completions=NS(create=crear)))
    fila = asyncio.run(carga_p13.prueba(cliente, "m", usuarios=2, peticiones=2, max_tokens=600))
    assert (fila["peticiones"], fila["errores"], fila["respuestas_vacias"]) == (4, 1, 2)
    assert fila["tipos_de_error"] == ["TimeoutError"]


# ------------------------------------------------------------------ caso de negocio


def test_caso_de_negocio():
    from equipos.e1_devassist.evals import caso_negocio_p13 as cn

    caso = cn.CasoNegocio("x", horas_ahorradas_mes=82, coste_hora=45, coste_implantacion=20_000,
                          coste_operacion_mes=570, riesgo=2, madurez_datos=4)
    assert cn.beneficio_mensual(caso) == 3120.0
    assert cn.meses_recuperacion(caso) == 6.5
    assert cn.roi_primer_anio(caso) == 87.2
    assert cn.recomendacion(caso) == "Adelante"
    sin_beneficio = cn.CasoNegocio("y", 5, 45, 20_000, 570, riesgo=2, madurez_datos=4)
    assert cn.meses_recuperacion(sin_beneficio) == float("inf") and cn.recomendacion(sin_beneficio) == "No recomendado"
    assert cn.recomendacion(cn.CasoNegocio("z", 82, 45, 20_000, 570, riesgo=4, madurez_datos=4)) == "Piloto acotado"


def test_horas_ahorradas_descuentan_los_fallos():
    from equipos.e1_devassist.evals import caso_negocio_p13 as cn

    assert cn.horas_ahorradas(82) == 82.0           # 60 revisiones × 82 min
    assert cn.horas_ahorradas(66, exactitud=0.5) == 30.5  # 60 × (0,5 × 66 − 0,5 × 5) min


def test_calibracion_del_juez_con_la_revision_manual():
    filas = [_fila("A", "normativa", 2), _fila("B", "normativa", 2), _fila("C", "tarea", 0), _fila("D", "tarea", 1)]
    manual = {"A": 2, "B": 0, "C": 2, "D": 1}
    c = evaluar_p13.calibracion(filas, manual)
    assert c["casos_revisados"] == 4 and c["acuerdo_exacto"] == 50.0 and c["acuerdo_correcta"] == 50.0
    assert c["exactitud_juez"] == 50.0 and c["exactitud_manual"] == 50.0
    assert c["juez_aprueba_y_persona_no"] == ["B"] and c["persona_aprueba_y_juez_no"] == ["C"]
    assert evaluar_p13.calibracion(filas, {}) == {"casos_revisados": 0}


def test_la_revision_manual_cubre_todo_el_conjunto_dorado():
    datos = json.loads(evaluar_p13.REVISION_MANUAL.read_text(encoding="utf-8"))["notas"]
    assert set(datos) == {c["id"] for c in evaluar_p13.cargar_casos()}
    assert all(v["puntuacion"] in (0, 1, 2) and v["comentario"] for v in datos.values())
