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
        # La persona ve qué petición originó la acción
        assert any("Ejecuta estas pruebas para tarifas/calculo.py." in md.value for md in app.markdown)

        # Sin nombre de la persona revisora no se puede decidir
        assert app.button(key="rechazar_pruebas").disabled
        app.sidebar.text_input(key="revisor").input("Revisora").run()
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
        # pytest corre en un subproceso sobre una copia del repositorio: en Windows tarda más de los
        # 3 s que AppTest concede por defecto
        assert app.button(key="aprobar_pruebas").disabled
        app.sidebar.text_input(key="revisor").input("Revisora").run()
        app.button(key="aprobar_pruebas").click().run(timeout=60)

        assert any("1 passed" in aviso.value for aviso in app.success)
        assert not any("Ejecución pendiente de aprobación" in aviso.value for aviso in app.warning)
        # El resultado queda en la conversación y en la memoria del agente, no en una caja suelta
        assert "resultado real de pytest" in app.chat_message[-1].markdown[0].value
        assert "aprobada por **Revisora**" in app.chat_message[-1].markdown[0].value
        decisiones = [paso for paso in app.session_state["agente"].traza.pasos
                      if paso["tipo"] == "confirmacion_humana"]
        assert decisiones[-1]["revisor"] == "Revisora"
        memoria = app.session_state["agente"].memoria.mensajes
        assert "las pruebas pasan" in memoria[-1]["content"]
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


def test_app_solo_muestra_fuentes_consultadas() -> None:
    """Un fichero que el modelo nombra sin haberlo consultado no aparece como fuente."""
    llm.usar_llm_falso([
        {"herramienta": "leer_fichero", "argumentos": {"ruta": "tarifas/calculo.py"}},
        "Según tarifas/calculo.py y 09_inventado.md la función usa float.\n\nFuente: tarifas/calculo.py",
    ])
    try:
        app = AppTest.from_file(str(APP)).run()
        app.chat_input[0].set_value("Revisa la función calc de tarifas/calculo.py.").run()

        assert app.chat_message[-1].caption[0].value == "Fuentes: tarifas/calculo.py"
    finally:
        llm.usar_llm_real()


def test_app_pendiente_no_se_presenta_como_rechazo() -> None:
    """Con la ejecución pendiente, la respuesta dice que espera tu aprobación (no «rechazada» ni «pasan»)."""
    codigo = "def test_prueba_local():\n    assert 1 == 1\n"
    llm.usar_llm_falso([
        {"herramienta": "ejecutar_pruebas", "argumentos": {"codigo_pruebas": codigo}},
        "Las pruebas pasan correctamente.\n\nFuente: ninguna",
    ])
    try:
        app = AppTest.from_file(str(APP)).run()
        app.chat_input[0].set_value("Ejecuta estas pruebas para tarifas/calculo.py.").run()

        texto = app.chat_message[-1].markdown[0].value
        assert "pendientes de tu aprobación" in texto
        assert "Rechazada" not in texto and "pasan correctamente" not in texto
    finally:
        llm.usar_llm_real()


def test_app_ofrece_ejecutar_las_pruebas_escritas_en_la_respuesta() -> None:
    """Si el modelo escribe pruebas sin llamar a ejecutar_pruebas, la persona puede aprobarlas igualmente."""
    llm.usar_llm_falso([
        "Propongo esta prueba:\n\n```python\ndef test_suma():\n    assert 1 + 1 == 2\n```\n\nFuente: ninguna",
    ])
    try:
        app = AppTest.from_file(str(APP)).run()
        app.chat_input[0].set_value("Propón una prueba pytest.").run()

        assert any("Ejecución pendiente de aprobación" in aviso.value for aviso in app.warning)
        assert any("el modelo no las ha ejecutado" in md.value for md in app.markdown)
        assert app.button(key="aprobar_pruebas").disabled
        app.sidebar.text_input(key="revisor").input("Revisora").run()
        app.button(key="aprobar_pruebas").click().run(timeout=60)
        assert any("1 passed" in aviso.value for aviso in app.success)
    finally:
        llm.usar_llm_real()
