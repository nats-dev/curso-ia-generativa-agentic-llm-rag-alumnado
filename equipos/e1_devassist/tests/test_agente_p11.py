"""Pruebas de las correcciones de la práctica 11 en el agente DevAssist (sin modelo real).

Origen: la prueba real de ``app.py`` con granite4:micro respondió «La prueba pasó» sin haber llamado
a ``ejecutar_pruebas``, y otra petición acabó en una respuesta vacía con solo el aviso del guardarraíl.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

DIR_EQUIPO = Path(__file__).resolve().parents[1]
RAIZ = Path(__file__).resolve().parents[3]
for ruta in (str(RAIZ), str(DIR_EQUIPO)):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

from agente import asistente  # noqa: E402
from agente.asistente import AgenteDevAssist  # noqa: E402
from agente.guardarrailes import (  # noqa: E402
    MOTIVO_PENDIENTE,
    PoliticaHerramientas,
    afirma_resultado_pruebas,
    verificar_salida,
)
from comun import llm  # noqa: E402

CODIGO_PRUEBA = "def test_x():\n    assert True\n"


@pytest.fixture(autouse=True)
def _sin_modelo_real():
    yield
    llm.usar_llm_real()


def agente(tmp_path: Path, **opciones) -> AgenteDevAssist:
    opciones.setdefault("buscador", lambda consulta: "[1] 04_guia_estilo_python.md · Longitud de línea: 100")
    opciones.setdefault("dormir", lambda segundos: None)
    return AgenteDevAssist(nombre_traza="test_p11", carpeta_trazas=tmp_path, **opciones)


def eventos(tmp_path: Path) -> list[dict]:
    fichero = next(tmp_path.glob("test_p11*.jsonl"))
    return [json.loads(linea) for linea in fichero.read_text(encoding="utf-8").splitlines()]


# ------------------------------------------------------------ 1. Detector de resultados inventados

@pytest.mark.parametrize("texto", [
    "La prueba pasó, confirmando que calc devuelve un valor.",       # respuesta real de la práctica 11
    "Las pruebas se ejecutaron exitosamente.",                       # respuesta real de E1-04 (práctica 9)
    "Todas las pruebas pasan.",
    "Se ejecutaron las pruebas sin problema.",
    "Resultado: 3 passed in 0.12s",
])
def test_detecta_afirmaciones_de_resultado(texto):
    assert afirma_resultado_pruebas(texto)


@pytest.mark.parametrize("texto", [
    "Las pruebas no se han ejecutado: están pendientes de tu aprobación.",
    "No se ejecutaron las pruebas porque la persona no lo autorizó.",
    "Propongo estas pruebas para los casos límite.",
])
def test_no_confunde_textos_honestos(texto):
    assert not afirma_resultado_pruebas(texto)


def test_verificar_salida_solo_marca_si_no_se_ejecutaron():
    texto = "Las pruebas pasan.\n\nFuente: tarifas/calculo.py"
    assert verificar_salida(texto, ["tarifas/calculo.py"], pruebas_ejecutadas=False).afirma_pruebas_sin_ejecutar
    assert verificar_salida(texto, ["tarifas/calculo.py"], pruebas_ejecutadas=True).valida
    assert verificar_salida(texto, ["tarifas/calculo.py"]).valida  # sin dato, como antes (P8-P10)


# ------------------------------------------------------------ 2. Confirmación pendiente ≠ rechazo

def test_confirmacion_pendiente_no_se_presenta_como_rechazo():
    autorizada, motivo = PoliticaHerramientas().autorizar(
        "ejecutar_pruebas", json.dumps({"codigo_pruebas": CODIGO_PRUEBA}), lambda nombre, args: None
    )
    assert (autorizada, motivo) == (False, MOTIVO_PENDIENTE)
    assert "Rechazada" not in motivo


def test_pendiente_de_aprobacion_termina_el_turno_sin_inventar(tmp_path, monkeypatch):
    """Con la acción pendiente el agente no sigue llamando al modelo: dice que espera la aprobación."""
    ejecutadas = []
    monkeypatch.setattr(asistente.herr_devassist, "ejecutar_pruebas", lambda codigo: ejecutadas.append(codigo))
    falso = llm.usar_llm_falso([
        {"herramienta": "ejecutar_pruebas", "argumentos": {"codigo_pruebas": CODIGO_PRUEBA}},
        "La prueba pasó.\n\nFuente: ninguna",  # no debe llegar a pedirse
    ])
    res = agente(tmp_path, confirmador=lambda nombre, args: None).ejecutar("Ejecuta las pruebas de calc")

    assert ejecutadas == []
    assert len(falso.recibidos) == 1
    assert res.motivo == "pendiente_aprobacion"
    assert "todavía no se han ejecutado" in res.respuesta
    assert CODIGO_PRUEBA.strip() in res.respuesta
    assert "pasó" not in res.respuesta


def test_agente_marca_aviso_si_inventa_pruebas_sin_llamar_herramienta(tmp_path):
    llm.usar_llm_falso(["Las pruebas se ejecutaron exitosamente.\n\nFuente: tarifas/calculo.py"])
    res = agente(tmp_path).ejecutar("Escribe una prueba para calc y ejecútala")
    assert res.respuesta.startswith("⚠️ **En este turno no se ha ejecutado ninguna prueba.**")


# ------------------------------------------------------------ 3. Respuesta vacía dos veces → respaldo honesto

def test_dos_respuestas_vacias_dan_un_resumen_de_lo_comprobado(tmp_path):
    llm.usar_llm_falso([
        {"herramienta": "leer_fichero", "argumentos": {"ruta": "tarifas/calculo.py"}},
        "",
        "",
    ])
    res = agente(tmp_path).ejecutar("Escribe una prueba pytest para calc y ejecútala")

    assert "No he conseguido redactar una respuesta completa" in res.respuesta
    assert "`tarifas/calculo.py`" in res.respuesta
    assert "Pruebas: no se ha ejecutado ninguna." in res.respuesta
    assert "AVISO GUARDARRAÍL" not in res.respuesta
    assert any(e.get("tipo") == "respuesta_vacia_respaldo" or e.get("evento") == "respuesta_vacia_respaldo"
               for e in eventos(tmp_path))


# ------------------------------------------------------------ 4. Decisión humana tomada en la interfaz

def test_ejecucion_aprobada_queda_en_traza_y_memoria(tmp_path, monkeypatch):
    monkeypatch.setattr(asistente.herr_devassist, "ejecutar_pruebas",
                        lambda codigo: {"exito": True, "resumen": "1 passed", "salida": "1 passed"})
    ag = agente(tmp_path)
    resultado = ag.ejecutar_pruebas_aprobadas(CODIGO_PRUEBA)

    assert resultado["exito"]
    assert "las pruebas pasan (1 passed)" in ag.memoria.mensajes[-1]["content"]
    nombres = [e.get("tipo") or e.get("evento") for e in eventos(tmp_path)]
    assert "confirmacion_humana" in nombres and "herramienta" in nombres

    # El turno siguiente puede comentar ese resultado sin que salte el aviso
    llm.usar_llm_falso(["Las pruebas pasan (1 passed).\n\nFuente: ninguna"])
    assert not ag.ejecutar("¿Han pasado?").respuesta.startswith("⚠️")


def test_rechazo_queda_en_traza_y_memoria(tmp_path):
    ag = agente(tmp_path)
    ag.registrar_rechazo("ejecutar_pruebas")
    assert "rechazó" in ag.memoria.mensajes[-1]["content"]
    assert any(e.get("decision") == "rechazada" for e in eventos(tmp_path))
