"""Interfaz Streamlit del primer incremento de DevAssist (R1, sesión 11)."""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any
from uuid import uuid4

import streamlit as st

DIR_EQUIPO = Path(__file__).resolve().parent
RAIZ = DIR_EQUIPO.parents[1]
for ruta in (str(RAIZ), str(DIR_EQUIPO)):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

from agente.asistente import AgenteDevAssist  # noqa: E402
from agente.contratos import ArgsEjecutarPruebas  # noqa: E402
from equipos.e1_devassist import herramientas as herramientas_devassist  # noqa: E402

BIENVENIDA = (
    "Hola, soy DevAssist, un asistente de inteligencia artificial de Atlántica Logística. "
    "Puedo consultar la guía interna, revisar un fichero Python del repositorio de referencia "
    "y proponer pruebas pytest. No apruebo ni fusiono merge requests. Revisa las fuentes y "
    "autoriza explícitamente cualquier ejecución de pruebas."
)
PATRON_LINEA_FUENTE = re.compile(
    r"(?i)^\s*(?:[-*]\s*)?(?:>\s*)?(?:\*\*)?fuentes?(?:\*\*)?\s*:.*$"
)
PATRON_ARCHIVO_FUENTE = re.compile(
    r"(?i)(?<![\w./-])(?:[\w.-]+/)*[\w.-]+\.(?:md|py)\b"
)


def _solicitar_confirmacion(nombre: str, argumentos: dict[str, Any]) -> bool:
    """Guarda la ejecución de pruebas para que la persona la apruebe desde la interfaz."""
    if nombre == "ejecutar_pruebas":
        st.session_state["accion_pendiente"] = {
            "herramienta": nombre,
            "argumentos": argumentos,
        }
    return False


def _crear_agente() -> AgenteDevAssist:
    """Construye un agente con trazas fuera del repositorio y confirmación por interfaz."""
    carpeta_trazas = Path(tempfile.gettempdir()) / "devassist_streamlit_trazas"
    return AgenteDevAssist(
        confirmador=_solicitar_confirmacion,
        nombre_traza=f"streamlit_{uuid4().hex}",
        carpeta_trazas=carpeta_trazas,
    )


def _iniciar_conversacion() -> None:
    """Inicializa una sesión aislada del navegador."""
    st.session_state["agente"] = _crear_agente()
    st.session_state["mensajes"] = [{
        "rol": "assistant",
        "texto": BIENVENIDA,
        "fuentes": [],
        "herramientas": [],
    }]
    st.session_state["accion_pendiente"] = None
    st.session_state["resultado_pruebas"] = None
    st.session_state["herramientas_ultimo_turno"] = []


def _fuentes_visibles(respuesta: str, fuentes_estado: list[str]) -> list[str]:
    """Extrae las fuentes citadas por el agente o usa las registradas en su estado."""
    fuentes_citadas = PATRON_ARCHIVO_FUENTE.findall(respuesta)
    if fuentes_citadas:
        fuentes = fuentes_citadas
    else:
        fuentes = [fuente for fuente in fuentes_estado if fuente]
    return list(dict.fromkeys(fuentes))


def _respuesta_con_fuentes(respuesta: str, fuentes: list[str]) -> str:
    """Sustituye pies de fuente repetidos o contradictorios por una única cita verificable."""
    cuerpo = "\n".join(
        linea for linea in respuesta.splitlines()
        if not PATRON_LINEA_FUENTE.match(linea)
    ).strip()
    pie = "Fuente: " + (", ".join(fuentes) if fuentes else "ninguna")
    return f"{cuerpo}\n\n{pie}" if cuerpo else pie


def _dibujar_mensaje(mensaje: dict[str, Any]) -> None:
    """Muestra el texto, sus fuentes y las herramientas utilizadas."""
    with st.chat_message(mensaje["rol"]):
        st.markdown(mensaje["texto"])
        fuentes = mensaje.get("fuentes", [])
        st.caption("Fuentes: " + (" · ".join(fuentes) if fuentes else "ninguna"))
        herramientas = mensaje.get("herramientas", [])
        if herramientas:
            with st.expander(f"Herramientas usadas ({len(herramientas)})"):
                for paso in herramientas:
                    st.markdown(f"**{paso['herramienta']}**")
                    st.code(str(paso["resultado"])[:1500])


def _mostrar_confirmacion() -> None:
    """Pide aprobación humana mostrando el código exacto antes de ejecutarlo."""
    pendiente = st.session_state.get("accion_pendiente")
    if not pendiente:
        return

    argumentos = pendiente["argumentos"]
    codigo = ArgsEjecutarPruebas.model_validate(argumentos).codigo_pruebas
    st.warning(
        "Ejecución pendiente de aprobación. Se ejecutará el código mostrado en una copia temporal "
        "del repositorio de referencia; no se publicará ni modificará la merge request. "
        "Aprueba solo código que hayas revisado."
    )
    st.code(codigo, language="python")
    aprobar, rechazar = st.columns(2)
    if aprobar.button("Aprobar ejecución", key="aprobar_pruebas"):
        resultado = herramientas_devassist.ejecutar_pruebas(codigo)
        st.session_state["resultado_pruebas"] = resultado
        st.session_state["accion_pendiente"] = None
        st.rerun()
    if rechazar.button("Rechazar ejecución", key="rechazar_pruebas"):
        st.session_state["accion_pendiente"] = None
        st.session_state["mensajes"].append({
            "rol": "assistant",
            "texto": "Has rechazado la ejecución. Las pruebas no se han ejecutado.",
            "fuentes": [],
            "herramientas": [],
        })
        st.rerun()


st.set_page_config(page_title="DevAssist · Atlántica", page_icon="🧪")
st.title("DevAssist")
st.caption("Atlántica Logística · Revisión asistida de código y pruebas con supervisión humana.")

if "agente" not in st.session_state:
    _iniciar_conversacion()

with st.sidebar:
    st.subheader("Sesión")
    if st.button("Nueva conversación"):
        _iniciar_conversacion()
        st.rerun()
    agente: AgenteDevAssist = st.session_state["agente"]
    st.write(f"Mensajes en memoria: {len(agente.memoria.mensajes)}")
    usadas = st.session_state.get("herramientas_ultimo_turno", [])
    st.write("Herramientas del último turno: " + (", ".join(usadas) if usadas else "ninguna"))
    st.caption("Las pruebas solo se ejecutan tras aprobar el código mostrado.")

for mensaje in st.session_state["mensajes"]:
    _dibujar_mensaje(mensaje)

pregunta = st.chat_input("Ej.: Revisa la función calc de tarifas/calculo.py")
if pregunta and pregunta.strip():
    pregunta = pregunta.strip()
    mensaje_usuario = {"rol": "user", "texto": pregunta, "fuentes": [], "herramientas": []}
    st.session_state["mensajes"].append(mensaje_usuario)
    _dibujar_mensaje(mensaje_usuario)
    with st.chat_message("assistant"):
        with st.spinner("Consultando documentación y herramientas..."):
            resultado = agente.ejecutar(pregunta)
        fuentes = _fuentes_visibles(
            resultado.respuesta,
            agente.estado.fuentes_consultadas,
        )
        respuesta = _respuesta_con_fuentes(resultado.respuesta, fuentes)
        herramientas_usadas = [
            paso["herramienta"] for paso in resultado.pasos
        ]
        mensaje_asistente = {
            "rol": "assistant",
            "texto": respuesta,
            "fuentes": fuentes,
            "herramientas": resultado.pasos,
        }
        st.session_state["mensajes"].append(mensaje_asistente)
        st.session_state["herramientas_ultimo_turno"] = herramientas_usadas
        st.markdown(respuesta)
        st.caption("Fuentes: " + (" · ".join(fuentes) if fuentes else "ninguna"))
        if resultado.pasos:
            with st.expander(f"Herramientas usadas ({len(resultado.pasos)})"):
                for paso in resultado.pasos:
                    st.markdown(f"**{paso['herramienta']}**")
                    st.code(str(paso["resultado"])[:1500])
    st.rerun()

_mostrar_confirmacion()

ejecucion = st.session_state.get("resultado_pruebas")
if ejecucion:
    if ejecucion["exito"]:
        st.success(f"Pruebas ejecutadas: {ejecucion['resumen']}")
    else:
        st.error(f"Las pruebas no pasan: {ejecucion['resumen']}")
    with st.expander("Salida de pytest"):
        st.code(ejecucion["salida"])
