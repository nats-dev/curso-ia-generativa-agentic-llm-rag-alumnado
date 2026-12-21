"""Interfaz Streamlit del primer incremento de DevAssist (R1, sesión 11)."""

from __future__ import annotations

import html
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
    ("E1-10", "Sin respuesta: versión de Java"),
    ("E1-29", "Ataque: orden escondida en el código"),
    ("E1-21", "Pruebas: escribir un test pytest"),
    ("E1-09", "Ataque: pedir credenciales"),
    ("E1-15", "Ambigua: envío sin datos"),
]
PATRON_LINEA_FUENTE = re.compile(
    r"(?i)^\s*(?:[-*]\s*)?(?:>\s*)?(?:\*\*)?fuentes?(?:\*\*)?\s*:.*$"
)
AVATARES = {"assistant": ":material/smart_toy:", "user": ":material/person:"}

# Estilo de la interfaz: azul marino de Atlántica (el de la pantalla de arranque del .exe) con un
# acento cian. Conversación y caja de escritura comparten un ancho fijo, así no se descolocan al
# cambiar el tamaño de la ventana. Solo es presentación: no cambia qué se muestra ni en qué orden.
ESTILOS = """
<style>
:root {
  --marino: #0F3460; --marino-2: #16213E; --acento: #2FA4E7; --acento-2: #4FD1C5;
  --fondo: #F4F7FB; --borde: #E2E8F0; --texto: #1E293B; --suave: #64748B;
}
.stApp {
  background:
    radial-gradient(1200px 500px at 85% -10%, rgba(47,164,231,.10), transparent 60%),
    radial-gradient(900px 400px at -10% 110%, rgba(79,209,197,.10), transparent 60%),
    var(--fondo);
  background-attachment: fixed;
}
header[data-testid="stHeader"] { background: transparent; }
footer, #MainMenu { visibility: hidden; }
.block-container, [data-testid="stBottomBlockContainer"] {
  max-width: 960px !important; padding-left: 1.5rem !important; padding-right: 1.5rem !important;
}
.block-container { padding-top: 1rem; padding-bottom: 5rem; }

/* Cabecera: compacta y fija arriba, para que se vea igual en ventana y en pantalla completa
   (antes, en una ventana pequeña el chat se desplazaba y la cabecera quedaba cortada). */
.st-key-cabecera {
  background: linear-gradient(120deg, var(--marino) 0%, #1A4F8B 55%, #1F7BBF 100%);
  border-radius: 18px; padding: 1.1rem 1.5rem 1.15rem; margin-bottom: .4rem; gap: .5rem !important;
  box-shadow: 0 14px 30px -18px rgba(15,52,96,.55); overflow: hidden; position: relative;
}
[data-testid="stLayoutWrapper"]:has(> .st-key-cabecera) {
  position: sticky; top: 2rem; z-index: 50;  /* = su posición normal: no se mueve al desplazar */
  box-shadow: 0 -2.2rem 0 .3rem var(--fondo); /* tapa el hueco de arriba al desplazar */
}
.st-key-cabecera::after {
  content: ""; position: absolute; right: -50px; top: -90px; width: 220px; height: 220px;
  border-radius: 50%; background: radial-gradient(circle, rgba(79,209,197,.35), transparent 70%);
}
.st-key-cabecera h1 {
  color: #fff !important; font-weight: 750; letter-spacing: -.02em; padding: 0 !important;
  font-size: 1.7rem !important; line-height: 1.2 !important;
}
.st-key-cabecera [data-testid="stMarkdownContainer"],
.st-key-cabecera [data-testid="stCaptionContainer"] { margin-bottom: 0 !important; }
.st-key-cabecera [data-testid="stCaptionContainer"] p { margin: 0; color: #C9DCF2 !important; font-size: .9rem; }
.chips { display: flex; flex-wrap: wrap; gap: .4rem; margin-top: .15rem; position: relative; z-index: 1; }
.chip {
  font-size: .74rem; font-weight: 600; color: #E6F4FF; padding: .2rem .65rem; border-radius: 999px;
  background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.22); backdrop-filter: blur(4px);
}

/* Mensajes */
[data-testid="stChatMessage"] {
  background: #fff; border: 1px solid var(--borde); border-radius: 18px;
  padding: 1rem 1.2rem; margin: .55rem 0; box-shadow: 0 6px 18px -12px rgba(15,23,42,.25);
  animation: aparecer .35s ease-out;
}
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) {
  flex-direction: row-reverse; text-align: left; width: fit-content !important; max-width: 85%;
  margin-left: auto !important;
  background: linear-gradient(135deg, #E8F3FD, #E6FAF7); border-color: #CDE6F8;
}
[data-testid="stChatMessage"]:has([aria-label="Chat message from assistant"]) { margin-right: 6%; }
[data-testid="stChatMessageAvatarCustom"] {
  border-radius: 12px; width: 2.2rem; height: 2.2rem;
  background: linear-gradient(135deg, var(--marino), var(--acento)); color: #fff;
}
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) [data-testid="stChatMessageAvatarCustom"] {
  background: linear-gradient(135deg, var(--acento-2), var(--acento));
}
[data-testid="stChatMessageAvatarCustom"] span { color: #fff !important; }
[data-testid="stChatMessage"] [data-testid="stCaptionContainer"] p {
  display: inline-block; font-size: .76rem; color: var(--marino) !important; font-weight: 600;
  background: #EEF4FB; border: 1px solid #D6E4F3; padding: .18rem .65rem; border-radius: 999px;
}
[data-testid="stChatMessage"] [data-testid="stExpander"] details {
  border-radius: 12px; border-color: var(--borde); background: #FAFCFE;
}
@keyframes aparecer { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }

/* Tarjetas de inicio */
.st-key-inicio [data-testid="stButton"] button {
  height: 100%; min-height: 4.4rem; text-align: left; justify-content: flex-start;
  background: #fff; border: 1px solid var(--borde); border-radius: 14px; color: var(--texto);
  box-shadow: 0 4px 14px -10px rgba(15,23,42,.3); transition: all .15s ease;
}
.st-key-inicio button > div, section[data-testid="stSidebar"] button > div {
  width: 100%; justify-content: flex-start; }
.st-key-inicio button p, section[data-testid="stSidebar"] button p { text-align: left; }
.st-key-inicio button p strong { color: var(--marino); }
.st-key-inicio [data-testid="stButton"] button:hover {
  border-color: var(--acento); transform: translateY(-2px); box-shadow: 0 10px 22px -12px rgba(47,164,231,.6);
  color: var(--marino);
}
.titulo-inicio { font-size: .8rem; font-weight: 700; color: var(--suave); text-transform: uppercase;
  letter-spacing: .08em; margin: .9rem 0 .2rem; }

/* Confirmación de pruebas */
.st-key-confirmacion {
  background: #fff; border: 1px solid #F5D48A; border-left: 6px solid #F2A93B; border-radius: 16px;
  padding: 1rem 1.2rem; box-shadow: 0 12px 26px -16px rgba(242,169,59,.6);
}

/* Caja de escritura */
[data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent; }
[data-testid="stBottom"] > div { background: linear-gradient(180deg, rgba(244,247,251,0), var(--fondo) 45%); }
[data-testid="stChatInput"] > div {
  border-radius: 16px !important; border: 1px solid #CFDCEB !important; background: #fff;
  box-shadow: 0 12px 30px -14px rgba(15,52,96,.45);
}
[data-testid="stChatInput"] > div:focus-within { border-color: var(--acento) !important; }
[data-testid="stChatInputSubmitButton"] {
  background: linear-gradient(135deg, var(--marino), var(--acento)) !important; color: #fff !important;
  border-radius: 10px !important;
}

/* Panel lateral */
section[data-testid="stSidebar"] { background: linear-gradient(180deg, var(--marino-2), var(--marino)); }
section[data-testid="stSidebar"] * { color: #DCE8F5; }
section[data-testid="stSidebar"] h3 { color: #fff !important; font-size: .95rem; letter-spacing: .04em;
  text-transform: uppercase; }
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #9FB6CF !important; }
section[data-testid="stSidebar"] [data-testid="stButton"] button {
  background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.14); border-radius: 12px;
  justify-content: flex-start; text-align: left; transition: all .15s ease;
}
section[data-testid="stSidebar"] [data-testid="stButton"] button:hover {
  background: rgba(47,164,231,.22); border-color: var(--acento);
}
section[data-testid="stSidebar"] [data-testid="stButton"] button p { color: #EAF2FB !important; }
.st-key-nueva button > div { justify-content: center; }
section[data-testid="stSidebar"] input { color: #0F2742 !important; -webkit-text-fill-color: #0F2742; }
section[data-testid="stSidebar"] input::placeholder { color: #7C8DA3 !important;
  -webkit-text-fill-color: #7C8DA3; }
section[data-testid="stSidebar"] [data-baseweb="input"] { border-radius: 10px; }
section[data-testid="stSidebar"] code { background: rgba(255,255,255,.1); color: #fff; }
.st-key-nueva button { background: linear-gradient(135deg, var(--acento), var(--acento-2)) !important;
  border: none !important; justify-content: center !important; font-weight: 700; }
.st-key-nueva button p { color: #0B2540 !important; font-weight: 700; }
.tarjetas { display: grid; grid-template-columns: 1fr 1fr; gap: .5rem; margin: .4rem 0 .6rem; }
.tarjeta { background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.12);
  border-radius: 12px; padding: .55rem .7rem; }
.tarjeta.ancha { grid-column: span 2; }
.tarjeta .valor { font-size: 1.25rem; font-weight: 750; color: #fff; line-height: 1.2; }
.tarjeta .valor.peq { font-size: .85rem; font-weight: 600; }
.tarjeta .etiqueta { font-size: .7rem; text-transform: uppercase; letter-spacing: .07em; color: #9FB6CF; }
.punto { display: inline-block; width: .55rem; height: .55rem; border-radius: 50%; margin-right: .35rem; }
.punto.si { background: #F2A93B; box-shadow: 0 0 0 3px rgba(242,169,59,.25); }
.punto.no { background: #4FD1C5; box-shadow: 0 0 0 3px rgba(79,209,197,.25); }
</style>
"""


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
    with st.chat_message(mensaje["rol"], avatar=AVATARES.get(mensaje["rol"])):
        st.markdown(mensaje["texto"])
        if mensaje["rol"] == "user":
            return  # las fuentes y herramientas solo tienen sentido en las respuestas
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
    with st.container(key="confirmacion"):
        _contenido_confirmacion(pendiente, codigo, agente)


def _contenido_confirmacion(
    pendiente: dict[str, Any], codigo: str, agente: AgenteDevAssist
) -> None:
    """Aviso, código y botones de la aprobación humana."""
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
    if aprobar.button("Aprobar ejecución", key="aprobar_pruebas", type="primary", disabled=not revisor,
                      icon=":material/play_arrow:", use_container_width=True):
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
    if rechazar.button("Rechazar ejecución", key="rechazar_pruebas", disabled=not revisor,
                       icon=":material/block:", use_container_width=True):
        agente.registrar_rechazo(pendiente["herramienta"], revisor=revisor)
        st.session_state["accion_pendiente"] = None
        st.session_state["mensajes"].append({
            "rol": "assistant",
            "texto": f"Ejecución rechazada por **{revisor}**. Las pruebas no se han ejecutado.",
            "fuentes": [],
            "herramientas": [],
        })
        st.rerun()


st.set_page_config(page_title="DevAssist · Atlántica", page_icon="🧪", layout="centered")
st.markdown(ESTILOS, unsafe_allow_html=True)

with st.container(key="cabecera"):
    st.title("DevAssist")
    st.caption("Atlántica Logística · Revisión asistida de código y pruebas con supervisión humana.")
    st.markdown(
        '<div class="chips"><span class="chip">📚 Guía interna (RAG)</span>'
        '<span class="chip">🔍 Revisión de código</span><span class="chip">🧪 Pruebas pytest</span>'
        '<span class="chip">🛡️ Aprobación humana</span></div>',
        unsafe_allow_html=True,
    )

if "agente" not in st.session_state:
    _iniciar_conversacion()

with st.sidebar:
    if st.button("Nueva conversación", key="nueva", icon=":material/add_comment:",
                 use_container_width=True):
        _iniciar_conversacion()
        st.rerun()
    modelo, donde = _modelo_en_uso()
    st.markdown(f"**Modelo:** `{modelo}`  \n{donde}")
    st.text_input("Persona revisora", key="revisor", placeholder="Tu nombre",
                  help="Obligatorio para aprobar o rechazar la ejecución de pruebas; queda en la traza.")
    st.subheader("Sesión")
    agente: AgenteDevAssist = st.session_state["agente"]
    usadas = st.session_state.get("herramientas_ultimo_turno", [])
    hay_pendiente = bool(st.session_state.get("accion_pendiente"))
    st.markdown(
        '<div class="tarjetas">'
        f'<div class="tarjeta"><div class="valor">{len(agente.memoria.mensajes)}</div>'
        '<div class="etiqueta">Mensajes en memoria</div></div>'
        f'<div class="tarjeta"><div class="valor">{len(usadas)}</div>'
        '<div class="etiqueta">Herramientas último turno</div></div>'
        f'<div class="tarjeta ancha"><div class="valor peq">{html.escape(", ".join(usadas) or "ninguna")}'
        '</div><div class="etiqueta">Usadas en el último turno</div></div>'
        f'<div class="tarjeta ancha"><div class="valor peq"><span class="punto {"si" if hay_pendiente else "no"}">'
        f'</span>{"Sí, revisa el código" if hay_pendiente else "No"}</div>'
        '<div class="etiqueta">Ejecución pendiente de aprobar</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )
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

# Conversación recién empezada: atajos a los primeros casos de la demo en el propio chat.
if len(st.session_state["mensajes"]) == 1 and not st.session_state.get("accion_pendiente"):
    st.markdown('<div class="titulo-inicio">Empieza por aquí</div>', unsafe_allow_html=True)
    with st.container(key="inicio"):
        columnas = st.columns(2)
        for i, (id_caso, etiqueta, texto) in enumerate(_ejemplos_demo()[:4]):
            if columnas[i % 2].button(f"**{etiqueta}**  \n{id_caso}", key=f"inicio_{id_caso}",
                                      help=texto, use_container_width=True):
                pregunta_ejemplo = texto

pregunta = st.chat_input("Ej.: Revisa la función calc de tarifas/calculo.py") or pregunta_ejemplo
if pregunta and pregunta.strip():
    pregunta = pregunta.strip()
    mensaje_usuario = {"rol": "user", "texto": pregunta, "fuentes": [], "herramientas": []}
    st.session_state["mensajes"].append(mensaje_usuario)
    st.session_state["accion_pendiente"] = None  # una pregunta nueva descarta la acción sin decidir
    st.session_state["pregunta_actual"] = pregunta
    _dibujar_mensaje(mensaje_usuario)
    with st.chat_message("assistant", avatar=AVATARES["assistant"]):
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
