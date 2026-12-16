"""Sesión 9 - Ejercicio 2: cliente de API robusto (timeouts, reintentos y errores).

Arranca antes la API simulada en otra terminal:
    python -m comun.api_backlog --fallos 0.3
y ejecuta:
    python sesion_09_herramientas_apis/ejercicios/s09_ej2_cliente_api.py
"""

from __future__ import annotations

import os
import time
from typing import Any, Callable
from urllib.parse import quote

import httpx

URL_API = os.getenv("API_BACKLOG_URL", "http://127.0.0.1:8765")
CODIGOS_TRANSITORIOS = {429, 500, 502, 503, 504}


class ErrorAPI(Exception):
    """Error de la API con código HTTP (None si no hubo respuesta) y detalle."""

    def __init__(self, codigo: int | None, detalle: str) -> None:
        super().__init__(f"{codigo}: {detalle}" if codigo else detalle)
        self.codigo, self.detalle = codigo, detalle


def espera_exponencial(intento: int, base: float = 0.5, maximo: float = 8.0) -> float:
    """Segundos de espera antes del reintento ``intento`` (1, 2, 3…): base × 2^(intento−1), sin superar ``maximo``."""
    if intento < 1:
        raise ValueError("El número de intento debe ser al menos 1")
    return min(base * 2 ** (intento - 1), maximo)


class ClienteBacklog:
    def __init__(self, url: str = URL_API, clave: str | None = None, tiempo_maximo: float = 5.0, reintentos: int = 3,
                 transporte: httpx.BaseTransport | None = None, dormir: Callable[[float], None] = time.sleep) -> None:
        if tiempo_maximo <= 0:
            raise ValueError("tiempo_maximo debe ser mayor que 0")
        if reintentos < 0:
            raise ValueError("reintentos no puede ser negativo")
        self.http = httpx.Client(base_url=url, timeout=tiempo_maximo, transport=transporte,
                                 headers={"X-Api-Key": clave or os.getenv("API_BACKLOG_CLAVE", "clave-curso")})
        self.reintentos, self.dormir = reintentos, dormir
        self.intentos_realizados = 0

    def _peticion(self, metodo: str, ruta: str, **opciones: Any) -> Any:
        """Hace la petición con reintentos y devuelve el JSON.

        - Respuesta 2xx → devuelve ``respuesta.json()``.
        - Código transitorio (``CODIGOS_TRANSITORIOS``) o ``httpx.TransportError`` (incluye timeouts):
          reintenta hasta ``reintentos`` veces, esperando ``espera_exponencial(n)`` con ``self.dormir``.
          Si se agotan, lanza ``ErrorAPI`` con el último código (None si fue de transporte).
        - Otro código 4xx/5xx → ``ErrorAPI`` inmediato con el campo «error» del JSON (o el texto).
        ``self.intentos_realizados`` cuenta todas las peticiones enviadas.
        """
        ultimo_codigo: int | None = None
        ultimo_detalle = ""
        for numero_peticion in range(self.reintentos + 1):
            self.intentos_realizados += 1
            try:
                respuesta = self.http.request(metodo, ruta, **opciones)
            except httpx.TransportError as error:
                ultimo_codigo = None
                ultimo_detalle = str(error) or type(error).__name__
            else:
                if 200 <= respuesta.status_code < 300:
                    try:
                        return respuesta.json()
                    except ValueError as error:
                        raise ErrorAPI(respuesta.status_code, f"Respuesta JSON no válida: {error}") from error

                ultimo_codigo = respuesta.status_code
                try:
                    cuerpo = respuesta.json()
                except ValueError:
                    cuerpo = None
                if isinstance(cuerpo, dict) and cuerpo.get("error"):
                    ultimo_detalle = str(cuerpo["error"])
                else:
                    ultimo_detalle = respuesta.text or f"Error HTTP {respuesta.status_code}"
                if ultimo_codigo not in CODIGOS_TRANSITORIOS:
                    raise ErrorAPI(ultimo_codigo, ultimo_detalle)

            if numero_peticion < self.reintentos:
                self.dormir(espera_exponencial(numero_peticion + 1))

        raise ErrorAPI(ultimo_codigo, ultimo_detalle)

    def listar(self, estado: str | None = None, sprint: int | None = None) -> list[dict]:
        """``GET /historias`` con los filtros que no sean None como parámetros de consulta."""
        parametros = {}
        if estado is not None:
            parametros["estado"] = estado
        if sprint is not None:
            parametros["sprint"] = sprint
        return self._peticion("GET", "/historias", params=parametros)

    def obtener(self, identificador: str) -> dict:
        return self._peticion("GET", f"/historias/{quote(identificador, safe='')}")

    def actualizar_estado(self, identificador: str, estado: str) -> dict:
        """``PATCH /historias/<id>`` con el cuerpo JSON ``{"estado": estado}``."""
        return self._peticion(
            "PATCH",
            f"/historias/{quote(identificador, safe='')}",
            json={"estado": estado},
        )


if __name__ == "__main__":
    cliente = ClienteBacklog()
    try:
        historias = cliente.listar(sprint=23)
        print(f"{len(historias)} historias del sprint 23 en {cliente.intentos_realizados} intentos")
        print(cliente.obtener("FARO-142")["titulo"])
        cliente.obtener("FARO-999")
    except ErrorAPI as error:
        print("ErrorAPI:", error.codigo, error.detalle)
