"""Registro de herramientas con contrato validado (Práctica 9 · DevAssist).

Es el ``Registro`` del ejercicio 1 de la sesión 9 adaptado al equipo: cada
herramienta declara sus argumentos con un modelo Pydantic, del que salen a la
vez el JSON Schema que ve el modelo y la validación de lo que propone.

Además incluye ``llamar_con_resiliencia``: timeout, reintentos con espera
exponencial y una excepción ``ServicioNoDisponible`` para el modo degradado.
"""

from __future__ import annotations

import concurrent.futures
import json
import time
from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel, ValidationError


class ServicioNoDisponible(Exception):
    """Un servicio externo (índice, modelo…) no responde tras los reintentos."""


@dataclass
class ResultadoHerramienta:
    ok: bool
    datos: Any = None
    error: str | None = None
    segundos: float = 0.0

    def como_texto(self) -> str:
        """Texto para el mensaje ``tool`` del modelo.

        - Éxito: los datos tal cual si ya son texto; si no, en JSON.
        - Error: ``ERROR: <mensaje>``, el mismo convenio que el resto del curso.
        """
        if not self.ok:
            return f"ERROR: {self.error}"
        if isinstance(self.datos, str):
            return self.datos
        return json.dumps(self.datos, ensure_ascii=False, default=str)


def describir_errores(error: ValidationError) -> str:
    """«Argumentos no válidos: campo: mensaje; campo: mensaje» (campos anidados unidos con «.»)."""
    partes = []
    for detalle in error.errors():
        campo = ".".join(str(trozo) for trozo in detalle.get("loc", ()))
        partes.append(f"{campo}: {detalle['msg']}" if campo else detalle["msg"])
    return "Argumentos no válidos: " + "; ".join(partes)


class Registro:
    """Herramientas del agente con su modelo de argumentos, descripción y si tienen efectos."""

    def __init__(self) -> None:
        self.herramientas: dict[str, tuple[Callable[..., Any], type[BaseModel], str, bool]] = {}

    def herramienta(self, argumentos: type[BaseModel], descripcion: str, con_efectos: bool = False,
                    nombre: str | None = None):
        """Decorador que registra una función. Por defecto, el nombre es el de la función."""
        def registrar(funcion: Callable[..., Any]) -> Callable[..., Any]:
            self.herramientas[nombre or funcion.__name__] = (funcion, argumentos, descripcion, con_efectos)
            return funcion

        return registrar

    def nombres(self) -> set[str]:
        return set(self.herramientas)

    def con_efectos(self) -> set[str]:
        return {nombre for nombre, (_, _, _, efectos) in self.herramientas.items() if efectos}

    def esquemas(self) -> list[dict]:
        """Definiciones en formato OpenAI. ``parameters`` sale de ``model_json_schema()`` sin ``title``."""
        definiciones = []
        for nombre, (_, modelo, descripcion, efectos) in self.herramientas.items():
            parametros = modelo.model_json_schema()
            parametros.pop("title", None)
            if efectos:
                descripcion = f"{descripcion} Acción con efectos: requiere confirmación humana."
            definiciones.append({"type": "function",
                                 "function": {"name": nombre, "description": descripcion, "parameters": parametros}})
        return definiciones

    def ejecutar(self, nombre: str, argumentos_json: str) -> ResultadoHerramienta:
        """Valida y ejecuta sin lanzar nunca excepciones."""
        if nombre not in self.herramientas:
            return ResultadoHerramienta(False, error=f"Herramienta desconocida: {nombre}")
        funcion, modelo, _, _ = self.herramientas[nombre]
        try:
            crudos = json.loads(argumentos_json) if argumentos_json and argumentos_json.strip() else {}
        except json.JSONDecodeError:
            return ResultadoHerramienta(False, error="Los argumentos no son JSON válido")
        try:
            validados = modelo.model_validate(crudos)
        except ValidationError as error:
            return ResultadoHerramienta(False, error=describir_errores(error))
        inicio = time.perf_counter()
        try:
            datos = funcion(**validados.model_dump())
        except Exception as error:  # una herramienta nunca debe tumbar el bucle del agente
            return ResultadoHerramienta(False, error=f"{type(error).__name__}: {error}",
                                        segundos=time.perf_counter() - inicio)
        return ResultadoHerramienta(True, datos=datos, segundos=time.perf_counter() - inicio)


# ---------------------------------------------------------------------------
# Resiliencia: timeout, reintentos y modo degradado
# ---------------------------------------------------------------------------

def _tipos_de_error() -> tuple[tuple[type[BaseException], ...], tuple[type[BaseException], ...]]:
    """(errores transitorios, de ellos los que son de tiempo agotado)."""
    transitorios: list[type[BaseException]] = [ConnectionError, TimeoutError, concurrent.futures.TimeoutError]
    de_tiempo: list[type[BaseException]] = [TimeoutError, concurrent.futures.TimeoutError]
    try:
        import httpx

        transitorios.append(httpx.TransportError)
        de_tiempo.append(httpx.TimeoutException)
    except ImportError:  # pragma: no cover
        pass
    try:
        import openai

        transitorios.extend([openai.APIConnectionError, openai.APITimeoutError])
        de_tiempo.append(openai.APITimeoutError)
    except ImportError:  # pragma: no cover
        pass
    return tuple(transitorios), tuple(de_tiempo)


ERRORES_TRANSITORIOS, ERRORES_DE_TIEMPO = _tipos_de_error()


def espera_exponencial(intento: int, base: float = 0.5, maximo: float = 8.0) -> float:
    """0,5 s, 1 s, 2 s… sin pasar de ``maximo``."""
    return min(maximo, base * 2 ** (intento - 1))


def _con_timeout(funcion: Callable[[], Any], segundos: float) -> Any:
    """Ejecuta ``funcion`` en un hilo y lanza ``TimeoutError`` si tarda más de ``segundos``.
    (El hilo no se puede matar: si el servicio responde tarde, su respuesta se descarta.)"""
    ejecutor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    try:
        return ejecutor.submit(funcion).result(timeout=segundos)
    except concurrent.futures.TimeoutError as error:
        raise TimeoutError(f"sin respuesta en {segundos:.0f} s") from error
    finally:
        ejecutor.shutdown(wait=False, cancel_futures=True)


def llamar_con_resiliencia(funcion: Callable[[], Any], *, servicio: str, timeout: float = 20.0,
                           reintentos: int = 2, reintentar_timeout: bool = True,
                           dormir: Callable[[float], None] = time.sleep) -> Any:
    """Llama a ``funcion`` con timeout y reintentos ante errores transitorios.

    Los errores no transitorios (un fichero que no existe, un argumento erróneo…) se propagan
    al momento: reintentarlos no sirve. Si se agotan los reintentos, lanza ``ServicioNoDisponible``.
    ``timeout`` es el presupuesto TOTAL: todos los intentos y esperas juntos no lo superan.
    Con ``reintentar_timeout=False`` un tiempo agotado no se reintenta (incluidos los del cliente HTTP
    o de OpenAI), porque si el servicio es lento, reintentar solo multiplica la espera.
    """
    limite = time.monotonic() + timeout
    ultimo: BaseException | None = None
    for intento in range(reintentos + 1):
        if intento:
            espera = espera_exponencial(intento)
            if time.monotonic() + espera >= limite:
                break  # no queda presupuesto para otro intento
            dormir(espera)
        try:
            return _con_timeout(funcion, max(0.01, limite - time.monotonic()))
        except ERRORES_TRANSITORIOS as error:
            ultimo = error
            if isinstance(error, ERRORES_DE_TIEMPO) and not reintentar_timeout:
                break
    raise ServicioNoDisponible(f"{servicio} no responde ({type(ultimo).__name__}: "
                               f"{ultimo}). No inventes el dato: informa a la persona de que no se ha podido "
                               "consultar.")
