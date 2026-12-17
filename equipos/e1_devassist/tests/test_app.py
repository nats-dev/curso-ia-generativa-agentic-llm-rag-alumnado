"""Pruebas de interfaz para el primer incremento de DevAssist."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from comun import llm

RAIZ = Path(__file__).resolve().parents[3]
APP = RAIZ / "equipos" / "e1_devassist" / "app.py"


def test_app_muestra_bienvenida_y_fuentes_sin_modelo_real() -> None:
    llm.usar_llm_falso(["Respuesta de prueba."])
    try:
        app = AppTest.from_file(str(APP)).run()
        assert "DevAssist" in app.title[0].value
        assert "inteligencia artificial" in app.chat_message[0].markdown[0].value

        app.chat_input[0].set_value("¿Qué longitud máxima de línea usamos?").run()

        assert app.chat_message[-1].markdown[0].value.startswith("Respuesta de prueba.")
        assert "Fuente: ninguna" in app.chat_message[-1].markdown[0].value
        assert "ninguna" in app.chat_message[-1].caption[0].value
    finally:
        llm.usar_llm_real()


def test_app_pide_confirmacion_antes_de_ejecutar_pruebas() -> None:
    codigo = "def test_prueba_local():\n    assert 1 == 1\n"
    llm.usar_llm_falso([
        {"herramienta": "ejecutar_pruebas", "argumentos": {"codigo_pruebas": codigo}},
        "La ejecución está pendiente de aprobación humana.",
    ])
    try:
        app = AppTest.from_file(str(APP)).run()
        app.chat_input[0].set_value(
            "Ejecuta estas pruebas para tarifas/calculo.py."
        ).run()

        assert any("Ejecución pendiente de aprobación" in aviso.value for aviso in app.warning)
        assert any(codigo.strip() in bloque.value for bloque in app.code)

        app.button(key="rechazar_pruebas").click().run()

        assert not any("Ejecución pendiente de aprobación" in aviso.value for aviso in app.warning)
        assert any("Las pruebas no se han ejecutado" in mensaje.markdown[0].value
                   for mensaje in app.chat_message)
    finally:
        llm.usar_llm_real()


def test_app_ejecuta_pruebas_solo_tras_aprobacion() -> None:
    codigo = "def test_prueba_local():\n    assert 1 == 1\n"
    llm.usar_llm_falso([
        {"herramienta": "ejecutar_pruebas", "argumentos": {"codigo_pruebas": codigo}},
        "La ejecución está pendiente de aprobación humana.",
    ])
    try:
        app = AppTest.from_file(str(APP)).run()
        app.chat_input[0].set_value(
            "Ejecuta estas pruebas para tarifas/calculo.py."
        ).run()

        assert any("Ejecución pendiente de aprobación" in aviso.value for aviso in app.warning)
        app.button(key="aprobar_pruebas").click().run()

        assert any("1 passed" in aviso.value for aviso in app.success)
        assert not any("Ejecución pendiente de aprobación" in aviso.value for aviso in app.warning)
    finally:
        llm.usar_llm_real()


def test_app_normaliza_fuentes_repetidas_y_contradictorias() -> None:
    llm.usar_llm_falso([
        {"herramienta": "leer_fichero", "argumentos": {"ruta": "tarifas/calculo.py"}},
        (
            "La revisión se basa en el fichero leído.\n\n"
            "**Fuente:** tarifas/calculo.py\n\n"
            "**Fuente:** ninguna (no se consultó documentación)."
        ),
    ])
    try:
        app = AppTest.from_file(str(APP)).run()
        app.chat_input[0].set_value(
            "Revisa la función calc de tarifas/calculo.py."
        ).run()

        texto = app.chat_message[-1].markdown[0].value
        assert texto.count("Fuente:") == 1
        assert "Fuente: tarifas/calculo.py" in texto
        assert "Fuente: ninguna" not in texto
        assert app.chat_message[-1].caption[0].value == "Fuentes: tarifas/calculo.py"
    finally:
        llm.usar_llm_real()
