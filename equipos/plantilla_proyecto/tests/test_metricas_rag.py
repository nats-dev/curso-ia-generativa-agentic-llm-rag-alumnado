"""Pruebas de las métricas de extremo a extremo (sin modelo)."""

from evals.metricas_rag import Resultado, agregar, checklist, cobertura, documentos_citados, evaluar_pregunta, se_abstiene


def test_abstencion_y_citas():
    assert se_abstiene("NO CONSTA en la documentación.")
    assert not se_abstiene("Con `black` [1].")
    assert documentos_citados("Dato [2] y [1], fuera [9]", ["a.md", "b.md"]) == {"a.md", "b.md"}


def test_cobertura():
    assert cobertura("Hasta 3 días.", "Hasta 3 días por semana en puestos elegibles") == 0.4
    assert cobertura("x", "sí") == 1.0


def test_evaluar_agregar_y_checklist():
    con = {"id": "P05", "fuente": "04.md", "respuesta": "Una aprobación"}
    sin = {"id": "P17", "fuente": None, "respuesta": "No consta"}
    filas = [evaluar_pregunta(con, Resultado("Necesita una aprobación [2].", ["08.md", "04.md"])),
             evaluar_pregunta(sin, Resultado("No consta en la documentación.", ["05.md"]))]
    assert filas[0] == {"id": "P05", "recuperacion_hit": True, "cita_correcta": True, "cobertura_respuesta": 1.0}
    agregado = agregar(filas + [{"id": "x", "recuperacion_hit": False}])
    assert agregado["recuperacion_hit"] == 0.5 and agregado["abstencion_correcta"] == 1.0
    lista = {f["criterio"]: f["cumple"] for f in checklist(agregado, {"recuperacion_hit": 0.9, "falta": 0.1})}
    assert lista == {"recuperacion_hit": False, "falta": False}
