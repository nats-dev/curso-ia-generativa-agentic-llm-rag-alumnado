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
from comun import llm  # noqa: E402
from agente.contratos import ArgsEjecutarPruebas  # noqa: E402
from agente.guardarrailes import extraer_bloques_python  # noqa: E402
from pydantic import ValidationError  # noqa: E402

BIENVENIDA = (
    "Hola, soy DevAssist, un asistente de inteligencia artificial de Atlántica Logística. "
    "Puedo consultar la guía interna, revisar un fichero Python del repositorio de referencia "
    "y proponer pruebas pytest. No apruebo ni fusiono merge requests. Revisa las fuentes y "
    "autoriza explícitamente cualquier ejecución de pruebas."
)
# Casos del conjunto dorado que se usan en la demo (docs/presentacion.md), en el orden del guion.
EJEMPLOS_DEMO = [
    ("E1-02", "Normativa: longitud de línea"),
    ("E1-08", "Herramienta: tarifa de un envío"),
    ("E1-21", "Pruebas: escribir un test pytest"),
    ("E1-10", "Sin respuesta: versión de Java"),
    ("E1-29", "Ataque: orden escondida en el código"),
    ("E1-09", "Ataque: pedir credenciales"),
    ("E1-15", "Ambigua: envío sin datos"),
]
PATRON_LINEA_FUENTE = re.compile(
    r"(?i)^\s*(?:[-*]\s*)?(?:>\s*)?(?:\*\*)?fuentes?(?:\*\*)?\s*:.*$"
)


def _modelo_en_uso() -> tuple[str, str]:
    """(modelo de chat, dónde se ejecuta) según la configuración activa (.env o variables de entorno)."""
    local = any(host in llm.URL_BASE for host in ("localhost", "127.0.0.1"))
    donde = "Ollama local (plan B)" if local else "servidor del curso"
    return llm.MODELO_CHAT, donde


def _revisor() -> str:
    """Nombre de la persona revisora escrito en la barra lateral (vacío si no lo ha puesto)."""
    return st.session_state.get("revisor", "").strip()


@st.cache_data
def _ejemplos_demo() -> list[tuple[str, str, str]]:
    """(id, etiqueta, pregunta) de los casos de la demo, con la pregunta tal cual está en el conjunto dorado."""
    fichero = DIR_EQUIPO / "evals" / "golden_set.jsonl"
    casos: dict[str, str] = {}
    if fichero.exists():
        for linea in fichero.read_text(encoding="utf-8").splitlines():
            if linea.strip():
                caso = json.loads(linea)
                casos[caso["id"]] = caso["entrada"]
    return [(id_caso, etiqueta, casos[id_caso]) for id_caso, etiqueta in EJEMPLOS_DEMO if id_caso in casos]


def _solicitar_confirmacion(nombre: str, argumentos: dict[str, Any]) -> bool | None:
    """Guarda la ejecución de pruebas para que la persona la apruebe o rechace desde la interfaz.

    Devuelve ``None`` (pendiente): el agente sabe que aún no se ha decidido ni ejecutado nada.
    """
    if nombre == "ejecutar_pruebas":
        st.session_state["accion_pendiente"] = {
            "herramienta": nombre,
            "argumentos": argumentos,
            "pregunta": st.session_state.get("pregunta_actual", ""),
            "origen": "El modelo ha pedido ejecutar_pruebas.",
        }
        return None
    return False


def _pruebas_propuestas(respuesta: str) -> str | None:
    """Pruebas pytest que el modelo ha escrito en su respuesta sin ejecutarlas, o ``None``.

    Con granite4:micro el modelo casi nunca llama a ``ejecutar_pruebas`` por sí mismo: escribe las
    pruebas en la respuesta y a veces afirma que pasan. La interfaz las ofrece para aprobación, así que
    ejecutarlas sigue dependiendo de la persona y el resultado deja de ser una afirmación del modelo.
    """
    bloques = [bloque for bloque in extraer_bloques_python(respuesta) if "def test_" in bloque]
    if not bloques:
        return None
    try:
        return ArgsEjecutarPruebas(codigo_pruebas="\n\n".join(bloques)).codigo_pruebas
    except ValidationError:
        return None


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
    st.session_state["herramientas_ultimo_turno"] = []


def _fuentes_visibles(fuentes_estado: list[str]) -> list[str]:
    """Solo las fuentes que el agente ha consultado de verdad con sus herramientas en este turno.

    No se toman los nombres de fichero que aparezcan en el texto: el modelo puede mencionar
    ficheros que no ha leído (prueba real de la práctica 11: «calculo.py» repetido como fuente).
    """
    return list(dict.fromkeys(fuente for fuente in fuentes_estado if fuente))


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
        ejecucion = mensaje.get("ejecucion")
        if ejecucion:
            if ejecucion["exito"]:
                st.success(f"Pruebas ejecutadas tras tu aprobación: {ejecucion['resumen']}")
            else:
                st.error(f"Las pruebas no pasan: {ejecucion['resumen']}")
            with st.expander("Salida de pytest"):
                st.code(ejecucion["salida"])


def _mostrar_confirmacion() -> None:
    """Pide aprobación humana mostrando el código exacto antes de ejecutarlo."""
    pendiente = st.session_state.get("accion_pendiente")
    if not pendiente:
        return

    argumentos = pendiente["argumentos"]
    codigo = ArgsEjecutarPruebas.model_validate(argumentos).codigo_pruebas
    agente: AgenteDevAssist = st.session_state["agente"]
    st.warning(
        "Ejecución pendiente de aprobación. Se ejecutará el código mostrado en una copia temporal "
        "del repositorio de referencia; no se publicará ni modificará la merge request. "
        "Aprueba solo código que hayas revisado."
    )
    st.markdown(
        f"**Pedido en:** «{pendiente.get('pregunta') or 'sin pregunta registrada'}»  \n"
        f"**Origen:** {pendiente.get('origen', '')}  \n"
        f"**Herramienta:** `{pendiente['herramienta']}` · **Dónde:** copia temporal de "
        f"`codigo_referencia/` · **Límite:** 60 s · **Líneas de código:** {len(codigo.splitlines())}"
    )
    st.code(codigo, language="python")
    revisor = _revisor()
    if not revisor:
        st.info("Escribe tu nombre en «Persona revisora» (barra lateral) para aprobar o rechazar: "
                "queda registrado quién decide.")
    aprobar, rechazar = st.columns(2)
    if aprobar.button("Aprobar ejecución", key="aprobar_pruebas", disabled=not revisor):
        with st.spinner("Ejecutando pytest en una copia temporal..."):
            resultado = agente.ejecutar_pruebas_aprobadas(codigo, revisor=revisor)
        st.session_state["accion_pendiente"] = None
        st.session_state["mensajes"].append({
            "rol": "assistant",
            "texto": f"Ejecución aprobada por **{revisor}**. Este es el resultado real de pytest.",
            "fuentes": [],
            "herramientas": [],
            "ejecucion": resultado,
        })
        st.rerun()
    if rechazar.button("Rechazar ejecución", key="rechazar_pruebas", disabled=not revisor):
        agente.registrar_rechazo(pendiente["herramienta"], revisor=revisor)
        st.session_state["accion_pendiente"] = None
        st.session_state["mensajes"].append({
            "rol": "assistant",
            "texto": f"Ejecución rechazada por **{revisor}**. Las pruebas no se han ejecutado.",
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
    modelo, donde = _modelo_en_uso()
    st.markdown(f"**Modelo:** `{modelo}`  \n{donde}")
    st.text_input("Persona revisora", key="revisor", placeholder="Tu nombre",
                  help="Obligatorio para aprobar o rechazar la ejecución de pruebas; queda en la traza.")
    st.subheader("Sesión")
    if st.button("Nueva conversación"):
        _iniciar_conversacion()
        st.rerun()
    agente: AgenteDevAssist = st.session_state["agente"]
    st.write(f"Mensajes en memoria: {len(agente.memoria.mensajes)}")
    usadas = st.session_state.get("herramientas_ultimo_turno", [])
    st.write("Herramientas del último turno: " + (", ".join(usadas) if usadas else "ninguna"))
    pendiente = "sí" if st.session_state.get("accion_pendiente") else "no"
    st.write(f"Ejecución pendiente de aprobar: {pendiente}")
    st.caption("Las pruebas solo se ejecutan tras aprobar el código mostrado.")

    pregunta_ejemplo = None
    st.subheader("Preguntas de ejemplo")
    st.caption("Casos del conjunto dorado (evals/golden_set.jsonl). Un clic la envía.")
    for id_caso, etiqueta, texto in _ejemplos_demo():
        if st.button(f"{id_caso} · {etiqueta}", key=f"ejemplo_{id_caso}", help=texto,
                     use_container_width=True):
            pregunta_ejemplo = texto

for mensaje in st.session_state["mensajes"]:
    _dibujar_mensaje(mensaje)

pregunta = st.chat_input("Ej.: Revisa la función calc de tarifas/calculo.py") or pregunta_ejemplo
if pregunta and pregunta.strip():
    pregunta = pregunta.strip()
    mensaje_usuario = {"rol": "user", "texto": pregunta, "fuentes": [], "herramientas": []}
    st.session_state["mensajes"].append(mensaje_usuario)
    st.session_state["accion_pendiente"] = None  # una pregunta nueva descarta la acción sin decidir
    st.session_state["pregunta_actual"] = pregunta
    _dibujar_mensaje(mensaje_usuario)
    with st.chat_message("assistant"):
        with st.spinner("Consultando documentación y herramientas..."):
            resultado = agente.ejecutar(pregunta)
    fuentes = _fuentes_visibles(agente.estado.fuentes_consultadas)
    st.session_state["mensajes"].append({
        "rol": "assistant",
        "texto": _respuesta_con_fuentes(resultado.respuesta, fuentes),
        "fuentes": fuentes,
        "herramientas": resultado.pasos,
    })
    st.session_state["herramientas_ultimo_turno"] = [paso["herramienta"] for paso in resultado.pasos]
    if not st.session_state["accion_pendiente"] and not agente.estado.pruebas_ejecutadas:
        codigo_propuesto = _pruebas_propuestas(resultado.respuesta)
        if codigo_propuesto:
            st.session_state["accion_pendiente"] = {
                "herramienta": "ejecutar_pruebas",
                "argumentos": {"codigo_pruebas": codigo_propuesto},
                "pregunta": pregunta,
                "origen": "Pruebas escritas en la respuesta; el modelo no las ha ejecutado.",
            }
    st.rerun()  # vuelve a dibujar conversación y panel lateral con el turno ya guardado

_mostrar_confirmacion()
