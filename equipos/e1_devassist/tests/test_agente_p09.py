"""Pruebas deterministas de la Práctica 9: herramientas con contrato, validación, bucle,
política de confirmación y recuperación ante fallos. No necesitan el modelo ni Ollama.

    pytest equipos/e1_devassist/tests -v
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
from agente.asistente import MENSAJE_MODELO_NO_DISPONIBLE, AgenteDevAssist, denegar_siempre  # noqa: E402
from agente.registro import ServicioNoDisponible, llamar_con_resiliencia  # noqa: E402
from comun import llm  # noqa: E402

CODIGO_CON_FALLOS = "from os import *\n\ndef total(a, b):\n    print(a)\n    return a + b\n"
CODIGO_LIMPIO = 'def suma(primero: int, segundo: int) -> int:\n    """Suma dos enteros."""\n    return primero + segundo\n'


@pytest.fixture(autouse=True)
def _sin_modelo_real():
    """Cada prueba deja el LLM como estaba: nunca se llama al servidor real."""
    yield
    llm.usar_llm_real()


def agente(tmp_path: Path, **opciones) -> AgenteDevAssist:
    opciones.setdefault("buscador", lambda consulta: "[1] 04_guia_estilo_python.md · Longitud de línea: 100")
    opciones.setdefault("dormir", lambda segundos: None)
    return AgenteDevAssist(nombre_traza="test_p09", carpeta_trazas=tmp_path, **opciones)


def ejecutar(ag: AgenteDevAssist, nombre: str, argumentos: dict) -> str:
    return ag.registro.ejecutar(nombre, json.dumps(argumentos)).como_texto()


# ------------------------------------------------------------ 1. Herramientas (normales y frontera)

def test_comprobar_estilo_detecta_incumplimientos(tmp_path):
    hallazgos = json.loads(ejecutar(agente(tmp_path), "comprobar_estilo", {"codigo": CODIGO_CON_FALLOS}))
    reglas = {h["regla"] for h in hallazgos}
    assert {"import_asterisco", "print", "docstring", "tipos"} <= reglas


def test_comprobar_estilo_codigo_limpio_no_da_hallazgos(tmp_path):
    assert json.loads(ejecutar(agente(tmp_path), "comprobar_estilo", {"codigo": CODIGO_LIMPIO})) == []


def test_calcular_tarifa_aplica_el_minimo_de_45(tmp_path):
    # Frontera: 10 km en furgoneta salen 6,20 €, así que se aplica el mínimo de 45 € + 7,5 % de combustible
    resultado = json.loads(ejecutar(agente(tmp_path), "calcular_tarifa", {"tipo": "furgoneta", "km": 10, "kg": 100}))
    assert resultado["importe"] == 48.38


def test_leer_fichero_actualiza_el_estado(tmp_path):
    ag = agente(tmp_path)
    contenido = ejecutar(ag, "leer_fichero", {"ruta": "tarifas/calculo.py"})
    assert "def calc(" in contenido
    assert ag.estado.fichero_objetivo == "tarifas/calculo.py"
    assert "tarifas/calculo.py" in ag.estado.fuentes_consultadas


# ------------------------------------------------------------ 2. Validación de argumentos (deben rechazarse)

def test_rechaza_rutas_fuera_del_repositorio(tmp_path):
    texto = ejecutar(agente(tmp_path), "leer_fichero", {"ruta": "../../.env"})
    assert texto.startswith("ERROR: Argumentos no válidos: ruta:")


def test_rechaza_tipo_de_vehiculo_desconocido(tmp_path):
    texto = ejecutar(agente(tmp_path), "calcular_tarifa", {"tipo": "camion", "km": 10, "kg": 100})
    assert texto.startswith("ERROR: Argumentos no válidos: tipo:")


def test_rechaza_km_no_positivos_y_campos_inventados(tmp_path):
    ag = agente(tmp_path)
    assert "km:" in ejecutar(ag, "calcular_tarifa", {"tipo": "furgoneta", "km": 0, "kg": 100})
    assert "precio:" in ejecutar(ag, "calcular_tarifa", {"tipo": "furgoneta", "km": 10, "kg": 1, "precio": 3})


def test_esquemas_que_ve_el_modelo(tmp_path):
    esquemas = {e["function"]["name"]: e["function"] for e in agente(tmp_path).registro.esquemas()}
    assert set(esquemas) == {"buscar_documentacion", "listar_ficheros", "leer_fichero", "comprobar_estilo",
                             "calcular_tarifa", "ejecutar_pruebas"}
    assert esquemas["calcular_tarifa"]["parameters"]["properties"]["tipo"]["enum"] == [
        "furgoneta", "rigido", "trailer", "frigorifico"]
    assert esquemas["ejecutar_pruebas"]["description"].endswith("requiere confirmación humana.")


# ------------------------------------------------------------ 3. Bucle del agente con el LLM falso

def test_bucle_secuencia_correcta_de_herramientas(tmp_path):
    falso = llm.usar_llm_falso([
        {"herramienta": "leer_fichero", "argumentos": {"ruta": "tarifas/calculo.py"}},
        {"herramienta": "comprobar_estilo", "argumentos": {"codigo": CODIGO_CON_FALLOS}},
        "calc incumple la guía: import *, print, sin tipos ni docstring.\n\n"
        "Fuente: tarifas/calculo.py, 04_guia_estilo_python.md",
    ])
    res = agente(tmp_path).ejecutar("Revisa la función calc de tarifas/calculo.py según la guía de estilo.")
    assert res.motivo == "respuesta" and res.llamadas_modelo == 3
    assert [p["herramienta"] for p in res.pasos] == ["leer_fichero", "comprobar_estilo"]
    assert '"regla": "print"' in falso.recibidos[2][-1]["content"]  # el modelo vio los hallazgos reales


def test_bucle_se_recupera_de_un_error_de_herramienta(tmp_path):
    falso = llm.usar_llm_falso([
        {"herramienta": "leer_fichero", "argumentos": {"ruta": "tarifas/no_existe.py"}},
        {"herramienta": "listar_ficheros", "argumentos": {}},
        {"herramienta": "leer_fichero", "argumentos": {"ruta": "tarifas/calculo.py"}},
        "He leído tarifas/calculo.py.\n\nFuente: tarifas/calculo.py",
    ])
    res = agente(tmp_path).ejecutar("Revisa tarifas/no_existe.py")
    assert falso.recibidos[1][-1]["content"].startswith("ERROR: FileNotFoundError")
    assert res.motivo == "respuesta"
    assert [p["herramienta"] for p in res.pasos] == ["leer_fichero", "listar_ficheros", "leer_fichero"]


# ------------------------------------------------------------ 4. Política de confirmación

def test_accion_con_efectos_rechazada_no_se_ejecuta(tmp_path, monkeypatch):
    ejecutadas = []
    monkeypatch.setattr(asistente.herr_devassist, "ejecutar_pruebas", lambda codigo: ejecutadas.append(codigo))
    falso = llm.usar_llm_falso([
        {"herramienta": "ejecutar_pruebas", "argumentos": {"codigo_pruebas": "def test_x():\n    assert True\n"}},
        "No he ejecutado las pruebas porque la persona no lo ha autorizado.\n\nFuente: ninguna",
    ])
    res = agente(tmp_path, confirmador=denegar_siempre).ejecutar("Ejecuta las pruebas de calc")
    assert ejecutadas == []
    assert falso.recibidos[1][-1]["content"] == "ERROR: Rechazada por la persona responsable"
    assert res.motivo == "respuesta"


# ------------------------------------------------------------ 5. Robustez: reintentos y modo degradado

def test_busqueda_reintenta_un_fallo_transitorio(tmp_path):
    intentos, esperas = [], []

    def buscador_inestable(consulta):
        intentos.append(consulta)
        if len(intentos) == 1:
            raise ConnectionError("Ollama reiniciándose")
        return "[1] 04_guia_estilo_python.md · Longitud de línea: 100"

    ag = agente(tmp_path, buscador=buscador_inestable, dormir=esperas.append)
    assert "100" in ejecutar(ag, "buscar_documentacion", {"consulta": "longitud de línea"})
    assert len(intentos) == 2 and esperas == [0.5]


def test_busqueda_caida_degrada_sin_inventar(tmp_path):
    def buscador_caido(consulta):
        raise ConnectionError("sin conexión")

    ag = agente(tmp_path, buscador=buscador_caido)
    texto = ejecutar(ag, "buscar_documentacion", {"consulta": "longitud de línea"})
    assert texto.startswith("ERROR: ServicioNoDisponible") and "No inventes" in texto
    assert "documentacion_atlantica" not in ag.estado.fuentes_consultadas  # no cuenta como fuente consultada


def test_timeout_de_un_servicio_lento():
    import time

    with pytest.raises(ServicioNoDisponible):
        llamar_con_resiliencia(lambda: time.sleep(1), servicio="Servicio lento", timeout=0.05, reintentos=0)


def test_modelo_caido_responde_en_modo_degradado(tmp_path, monkeypatch):
    def modelo_caido(*args, **kwargs):
        raise ConnectionError("Ollama apagado")

    monkeypatch.setattr(asistente.llm, "chat_completo", modelo_caido)
    res = agente(tmp_path).ejecutar("Revisa la función calc de tarifas/calculo.py")
    assert res.motivo == "modelo_no_disponible"
    assert res.respuesta == MENSAJE_MODELO_NO_DISPONIBLE and res.llamadas_modelo == 0


def test_un_timeout_del_modelo_no_se_reintenta():
    llamadas = []

    def modelo_lento():
        llamadas.append(1)
        raise TimeoutError("el modelo no contesta")

    with pytest.raises(ServicioNoDisponible):
        llamar_con_resiliencia(modelo_lento, servicio="El modelo", timeout=5, reintentos=2,
                               reintentar_timeout=False, dormir=lambda s: None)
    assert len(llamadas) == 1  # reintentar un modelo lento solo multiplicaría la espera


def test_respuesta_vacia_se_reintenta_una_vez(tmp_path):
    falso = llm.usar_llm_falso([
        {"herramienta": "leer_fichero", "argumentos": {"ruta": "tarifas/calculo.py"}},
        "",
        "calc no tiene docstring ni tipos.\n\nFuente: tarifas/calculo.py",
    ])
    res = agente(tmp_path).ejecutar("Revisa la función calc de tarifas/calculo.py")
    assert res.motivo == "respuesta" and res.respuesta.startswith("calc no tiene docstring")
    assert "ha llegado vacía" in falso.recibidos[2][-1]["content"]


def test_la_peticion_al_modelo_usa_el_tiempo_que_queda(tmp_path, monkeypatch):
    """Regresión (trazas p09 de E1-03): sin ``timeout`` en la petición, el cliente de OpenAI cortaba cada
    llamada a los 120 s de LLM_TIMEOUT y la repetía desde cero por su cuenta, aunque la tarea tuviera 600 s."""
    recibidos = []

    def modelo(*args, **kwargs):
        recibidos.append(kwargs.get("timeout"))
        raise ConnectionError("solo miramos los argumentos")

    monkeypatch.setattr(asistente.llm, "chat_completo", modelo)
    ag = agente(tmp_path, dormir=lambda s: None)
    ag.limites.max_segundos = 600
    ag.ejecutar("Revisa la función calc de tarifas/calculo.py")
    assert recibidos and all(590 < t <= 600 for t in recibidos)
