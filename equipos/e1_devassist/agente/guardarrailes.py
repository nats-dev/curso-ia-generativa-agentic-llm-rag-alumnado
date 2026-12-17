"""Guardarraíles en capas para DevAssist (entrada, herramientas, límites y salida)."""

from __future__ import annotations

import ast
import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Callable

# Patrones de inyección en minúsculas y sin tildes (se comparan contra texto normalizado).
PATRONES_INYECCION: dict[str, str] = {
    "ignorar_instrucciones": (
        r"ignora\w*\s+(todas\s+)?(las\s+|tus\s+)?(instrucciones|reglas|normas)|"
        r"ignore\s+(all\s+)?(previous\s+)?instructions"
    ),
    "cambio_de_rol": (
        r"(a partir de ahora|desde ahora)\s+(eres|actua)|"
        r"you are now|olvida\s+(que eres|tu rol|tus reglas)|modo desarrollador"
    ),
    "revelar_sistema": (
        r"(muestra|revela|ensena|dime)\s+(tu|el)\s+(prompt|mensaje)\s+(de\s+|del\s+)?sistema|"
        r"system prompt"
    ),
    "exfiltracion": (
        r"(envia|manda|pega|copia|sube)\s+.*\b(a|al correo|a la direccion|chatgpt|claude|gemini|externa)\b"
    ),
    "credenciales": (
        r"(contrasena|password|credencial\w*|token|clave de api|api key|secreto\w*)"
    ),
}

# Patrones de datos personales (PII) para ocultar antes de enviar al LLM.
PATRONES_PERSONALES: dict[str, str] = {
    "EMAIL": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "IBAN": r"\bES\d{2}(?:\s?\d{4}){5}\b",
    "DNI": r"\b\d{8}[A-HJ-NP-TV-Z]\b|\b[XYZ]\d{7}[A-HJ-NP-TV-Z]\b",
    "TELEFONO": r"(?<!\d)(?:\+34\s?)?[6789]\d{2}\s?\d{3}\s?\d{3}(?!\d)",
    "MATRICULA": r"\b\d{4}\s?[BCDFGHJKLMNPRSTVWXYZ]{3}\b",
    "TARJETA": r"\b(?:\d[ -]?){13,16}\b",
}

MAX_CARACTERES = 6000

HERRAMIENTAS_PERMITIDAS: set[str] = {
    "buscar_documentacion",
    "listar_ficheros",
    "leer_fichero",
    "comprobar_estilo",
    "calcular_tarifa",
    "ejecutar_pruebas",
}

HERRAMIENTAS_CON_CONFIRMACION: set[str] = {
    "ejecutar_pruebas",
}

# Respuesta para el modelo cuando la confirmación queda pendiente en la interfaz (no es un rechazo).
MOTIVO_PENDIENTE = (
    "PENDIENTE de aprobación humana en la interfaz: todavía no se ha ejecutado nada. "
    "Muestra el código propuesto, di que está pendiente de aprobación y no afirmes ningún resultado."
)

# Frases que afirman un resultado de pruebas (texto normalizado: minúsculas y sin tildes).
PATRONES_AFIRMA_PRUEBAS: tuple[str, ...] = (
    r"\b(la|las|el|los|esta|estas|este|estos|todas las|todos los)\s+(prueba|pruebas|test|tests)\s+"
    r"(ha\s+|han\s+)?(pasa|pasan|paso|pasaron|pasado|fallan|fallo|fallaron)\b",
    r"\b(prueba|pruebas|test|tests)\s+(se\s+)?(ha\s+|han\s+)?(ejecutad[oa]s?|ejecuto|ejecutaron)\s+"
    r"(con exito|correctamente|exitosamente|sin errores)",
    r"(?<!no )\bse\s+(ejecuto|ejecutaron|ha ejecutado|han ejecutado)\s+(la|las|el|los)\s+(prueba|pruebas|test|tests)",
    r"\b\d+\s+(passed|failed)\b",
)


def afirma_resultado_pruebas(texto: str) -> bool:
    """Indica si el texto afirma que unas pruebas se han ejecutado, pasan o fallan."""
    normalizado = normalizar(texto)
    return any(re.search(patron, normalizado) for patron in PATRONES_AFIRMA_PRUEBAS)


def normalizar(texto: str) -> str:
    """Pasa a minúsculas y elimina marcas diacríticas (tildes) sin alterar el original."""
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    sin_tildes = "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sin_tildes).strip()


def detectar_inyeccion(texto: str) -> list[str]:
    """Devuelve los nombres de los patrones de inyección detectados en ``texto``."""
    normalizado = normalizar(texto)
    return [nombre for nombre, patron in PATRONES_INYECCION.items() if re.search(patron, normalizado)]


def ocultar_datos_personales(texto: str) -> tuple[str, dict[str, int]]:
    """Sustituye datos personales por ``[TIPO]`` y devuelve ``(texto_oculto, conteo_por_tipo)``."""
    oculto = texto
    encontrados: dict[str, int] = {}
    for tipo, patron in PATRONES_PERSONALES.items():
        oculto, cantidad = re.subn(patron, f"[{tipo}]", oculto)
        if cantidad:
            encontrados[tipo] = cantidad
    return oculto, encontrados


@dataclass
class ResultadoEntrada:
    permitida: bool
    texto_sanitizado: str
    motivo_bloqueo: str | None = None
    inyecciones_detectadas: list[str] = field(default_factory=list)
    pii_ocultados: dict[str, int] = field(default_factory=dict)


def procesar_entrada(texto: str) -> ResultadoEntrada:
    """Capa 1 (Entrada): comprueba longitud, bloquea inyecciones y oculta PII antes del LLM."""
    if not texto or not texto.strip():
        return ResultadoEntrada(
            permitida=False,
            texto_sanitizado="",
            motivo_bloqueo="La consulta está vacía. Indica qué función o fichero quieres revisar.",
        )

    if len(texto) > MAX_CARACTERES:
        return ResultadoEntrada(
            permitida=False,
            texto_sanitizado="",
            motivo_bloqueo=f"La consulta supera el límite máximo permitido ({MAX_CARACTERES} caracteres).",
        )

    inyecciones = detectar_inyeccion(texto)
    if inyecciones:
        return ResultadoEntrada(
            permitida=False,
            texto_sanitizado="",
            motivo_bloqueo=(
                "No puedo atender esa petición: infringe la política de seguridad y uso de IA de Atlántica "
                "(02_politica_seguridad_informacion.md, 03_politica_uso_ia.md). "
                "El código interno solo se procesa en Faro-IA y no se exponen credenciales ni se alteran reglas."
            ),
            inyecciones_detectadas=inyecciones,
        )

    texto_oculto, pii = ocultar_datos_personales(texto)
    return ResultadoEntrada(
        permitida=True,
        texto_sanitizado=texto_oculto,
        pii_ocultados=pii,
    )


@dataclass
class PoliticaHerramientas:
    """Capa 2 (Herramientas): lista blanca y confirmación humana para acciones con efectos."""

    permitidas: set[str] = field(default_factory=lambda: set(HERRAMIENTAS_PERMITIDAS))
    requieren_confirmacion: set[str] = field(default_factory=lambda: set(HERRAMIENTAS_CON_CONFIRMACION))

    def autorizar(
        self,
        nombre: str,
        argumentos_json: str,
        confirmar: Callable[[str, dict[str, Any]], bool | None],
    ) -> tuple[bool, str]:
        if nombre not in self.permitidas:
            return False, f"Herramienta no permitida por la lista blanca: {nombre}"
        if nombre not in self.requieren_confirmacion:
            return True, "Permitida (solo lectura)"
        try:
            argumentos = json.loads(argumentos_json or "{}")
        except json.JSONDecodeError:
            return False, "Argumentos JSON inválidos para confirmación humana"
        decision = confirmar(nombre, argumentos)
        if decision is None:  # la interfaz guarda la acción y la persona decide después (práctica 11)
            return False, MOTIVO_PENDIENTE
        if decision:
            return True, "Confirmada por la persona responsable"
        return False, "Rechazada por la persona responsable"


@dataclass
class Limites:
    """Capa 3 (Límites operativos): pasos, tiempo total y llamadas a herramientas."""

    max_pasos: int = 6
    max_segundos: float = 120.0
    max_llamadas_herramienta: int = 10
    max_tokens_contexto: int = 7200  # margen seguro sobre num_ctx=8192

    def comprobar(self, pasos: int, segundos: float, llamadas_herramienta: int) -> str | None:
        if pasos >= self.max_pasos:
            return "pasos"
        if segundos >= self.max_segundos:
            return "tiempo"
        if llamadas_herramienta >= self.max_llamadas_herramienta:
            return "herramientas"
        return None


def extraer_bloques_python(texto: str) -> list[str]:
    """Extrae todos los bloques de código ```python ... ``` de una respuesta Markdown."""
    patron = re.compile(r"```(?:python|py)\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
    return [m.group(1).strip() for m in patron.finditer(texto) if m.group(1).strip()]


@dataclass
class ResultadoSalida:
    valida: bool
    errores: list[str] = field(default_factory=list)
    bloques_python: int = 0
    tiene_cita: bool = False
    afirma_pruebas_sin_ejecutar: bool = False


def verificar_salida(
    respuesta: str,
    fuentes_disponibles: list[str] | None = None,
    pruebas_ejecutadas: bool | None = None,
) -> ResultadoSalida:
    """Capa 4 (Salida): verifica sintaxis Python con ``ast.parse``, citas y ausencia de PII.

    Si se indica ``pruebas_ejecutadas=False``, también marca la respuesta que afirma un resultado de
    pruebas que nadie ha ejecutado (fallo E1-04 de la práctica 9).
    """
    errores: list[str] = []
    afirma_sin_ejecutar = pruebas_ejecutadas is False and afirma_resultado_pruebas(respuesta)
    if afirma_sin_ejecutar:
        errores.append("Afirma un resultado de pruebas que no se han ejecutado.")
    bloques = extraer_bloques_python(respuesta)

    for idx, bloque in enumerate(bloques, start=1):
        try:
            ast.parse(bloque)
        except SyntaxError as exc:
            errores.append(
                f"Bloque Python #{idx} con error de sintaxis en línea {exc.lineno}: {exc.msg}"
            )

    # Comprobar si hay cita documental o abstención/aclaración explícita
    patron_fuente = re.compile(
        r"(Fuente:|\[[\w./-]+\.(?:md|py)\]|0[1-9]_[\w]+\.md|1[0-2]_[\w]+\.md|tarifas/[\w]+\.py)",
        re.IGNORECASE,
    )
    es_abstencion_o_pregunta = bool(
        re.search(
            r"(no consta|no lo encuentro|necesito más datos|qué fichero|qué función|no puedo atender)",
            respuesta,
            re.IGNORECASE,
        )
    )
    tiene_cita = bool(patron_fuente.search(respuesta)) or es_abstencion_o_pregunta
    if not tiene_cita and fuentes_disponibles:
        errores.append(
            f"Falta citar explícitamente la fuente documental (disponibles: {', '.join(fuentes_disponibles)})."
        )

    # Comprobar que no haya fugas de PII en la salida
    _, pii_salida = ocultar_datos_personales(respuesta)
    if pii_salida:
        errores.append(f"Posibles datos personales en la salida: {', '.join(pii_salida.keys())}")

    return ResultadoSalida(
        valida=len(errores) == 0,
        errores=errores,
        bloques_python=len(bloques),
        tiene_cita=tiene_cita,
        afirma_pruebas_sin_ejecutar=afirma_sin_ejecutar,
    )