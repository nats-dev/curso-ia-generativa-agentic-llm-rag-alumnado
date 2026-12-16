"""Servidor MCP de DevAssist (Equipo 1 · Reto R1). Práctica 10.

Expone las herramientas del reto a cualquier cliente MCP (el agente, un IDE, un asistente de escritorio)
con las MISMAS restricciones que tienen dentro del agente:

- Contratos de la P9 (``agente/contratos.py``): cada llamada se valida con su modelo Pydantic antes de
  ejecutarse (rutas con patrón cerrado, tipos ``Literal``, rangos, tamaños máximos, campos inventados
  rechazados).
- Solo lectura sobre ``datos/atlantica/codigo`` (``_ruta_segura`` de ``herramientas.py`` como segunda barrera).
- ``ejecutar_pruebas`` ejecuta código generado: un servidor MCP no puede pedir confirmación a la persona,
  así que está DESACTIVADA por defecto. Solo la activa la persona responsable al lanzar el servidor con
  ``DEVASSIST_MCP_PERMITIR_PRUEBAS=1``; aun así, se ejecuta en una copia temporal y con 60 s como máximo.
- Los errores llegan al cliente como ``is_error`` con un mensaje que el modelo puede usar (sin trazas internas).

Transporte stdio (lo lanza el cliente). Para probarlo con el cliente del ejercicio 2:
    python sesion_10_multiagente_frameworks/ejercicios/s10_ej2_cliente_mcp.py   (cambiando SERVIDOR por esta ruta)

Ojo: esta carpeta NO lleva ``__init__.py`` a propósito, para que ``import mcp`` siga siendo el paquete oficial.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Annotated, Any

DIR_EQUIPO = Path(__file__).resolve().parents[1]
RAIZ = Path(__file__).resolve().parents[3]
for ruta in (str(RAIZ), str(DIR_EQUIPO)):
    if ruta not in sys.path:
        sys.path.append(ruta)  # al final: que «mcp» se resuelva siempre al paquete instalado

from mcp.server import MCPServer  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from mcp.types import ToolAnnotations  # noqa: E402
from pydantic import BaseModel, ValidationError  # noqa: E402
from pydantic.fields import FieldInfo  # noqa: E402
from pydantic_core import PydanticUndefined  # noqa: E402

from comun.documentos import CARPETA_DOCUMENTOS  # noqa: E402
from equipos.e1_devassist import herramientas as herr_devassist  # noqa: E402
from agente.contratos import (  # noqa: E402
    DESCRIPCIONES,
    ArgsBuscarDoc,
    ArgsCalcularTarifa,
    ArgsComprobarEstilo,
    ArgsEjecutarPruebas,
    ArgsLeerFichero,
    Cliente,
    TipoVehiculo,
)
from agente.registro import describir_errores  # noqa: E402

VARIABLE_PERMISO_PRUEBAS = "DEVASSIST_MCP_PERMITIR_PRUEBAS"
TIEMPO_MAXIMO_PRUEBAS = 60

servidor = MCPServer(
    "devassist-atlantica",
    instructions=("Herramientas de DevAssist (Atlántica Logística, ficticia): leer y revisar el código Python del "
                  "repositorio frente a la guía de estilo ATL-DES-004, calcular tarifas con el código actual y buscar "
                  "en la documentación interna. Todas son de solo lectura salvo ejecutar_pruebas, que está "
                  "desactivada salvo que la persona responsable la habilite."),
)

SOLO_LECTURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True,
                               open_world_hint=False)


def _validar(modelo: type[BaseModel], **argumentos: Any) -> BaseModel:
    """Valida con el contrato de la P9. ``ToolError`` (fallo previsto: el cliente recibe el mensaje y
    ``is_error``) con el mismo texto que recibe el agente; cualquier otra excepción el SDK la oculta."""
    try:
        return modelo.model_validate(argumentos)
    except ValidationError as error:
        raise ToolError(describir_errores(error)) from None


def _campo(modelo: type[BaseModel], nombre: str) -> FieldInfo:
    """Restricciones y descripción del campo tal como están en el contrato, para el esquema que ve el cliente.
    (Sin el valor por defecto: el de la firma manda.) La validación completa la sigue haciendo ``_validar``."""
    original = modelo.model_fields[nombre]
    return FieldInfo.merge_field_infos(original, default=PydanticUndefined)


def pruebas_permitidas() -> bool:
    """La decisión la toma una persona al lanzar el servidor, nunca el cliente ni el modelo."""
    return os.environ.get(VARIABLE_PERMISO_PRUEBAS) == "1"


# ---------------------------------------------------------------------------
# Herramientas (funciones normales: las pruebas las llaman directamente)
# ---------------------------------------------------------------------------

def listar_ficheros() -> list[str]:
    return herr_devassist.listar_ficheros()


def leer_fichero(ruta: Annotated[str, _campo(ArgsLeerFichero, "ruta")]) -> str:
    args = _validar(ArgsLeerFichero, ruta=ruta)
    try:
        return herr_devassist.leer_fichero(args.ruta)  # _ruta_segura: segunda barrera ante «..»
    except (FileNotFoundError, PermissionError) as error:
        raise ToolError(f"{type(error).__name__}: {error}. Usa listar_ficheros para ver las rutas.") from None


def comprobar_estilo(codigo: Annotated[str, _campo(ArgsComprobarEstilo, "codigo")]) -> list[dict[str, Any]]:
    args = _validar(ArgsComprobarEstilo, codigo=codigo)
    return herr_devassist.comprobar_estilo(args.codigo)


def calcular_tarifa(
    tipo: Annotated[TipoVehiculo, _campo(ArgsCalcularTarifa, "tipo")],
    km: Annotated[float, _campo(ArgsCalcularTarifa, "km")],
    kg: Annotated[float, _campo(ArgsCalcularTarifa, "kg")],
    cliente: Annotated[Cliente | None, _campo(ArgsCalcularTarifa, "cliente")] = None,
    urgente: Annotated[bool, _campo(ArgsCalcularTarifa, "urgente")] = False,
) -> dict[str, Any]:
    args = _validar(ArgsCalcularTarifa, tipo=tipo, km=km, kg=kg, cliente=cliente, urgente=urgente)
    importe = herr_devassist.calcular_tarifa(**args.model_dump())
    return {"importe": importe, "fuente": "tarifas/calculo.py (código actual)"}


def buscar_documentacion(consulta: Annotated[str, _campo(ArgsBuscarDoc, "consulta")]) -> str:
    args = _validar(ArgsBuscarDoc, consulta=consulta)
    from comun.herramientas import buscar_documentacion as buscar_en_comun  # carga perezosa (embeddings)

    return buscar_en_comun(args.consulta, k=3)


def ejecutar_pruebas(codigo_pruebas: Annotated[str, _campo(ArgsEjecutarPruebas, "codigo_pruebas")]) -> dict[str, Any]:
    if not pruebas_permitidas():
        raise ToolError(
            "PermissionError: ejecutar_pruebas requiere confirmación humana y está desactivada en este servidor. La persona "
            f"responsable debe lanzarlo con {VARIABLE_PERMISO_PRUEBAS}=1. Entrega las pruebas SIN VERIFICAR.")
    args = _validar(ArgsEjecutarPruebas, codigo_pruebas=codigo_pruebas)
    return herr_devassist.ejecutar_pruebas(args.codigo_pruebas, tiempo_maximo=TIEMPO_MAXIMO_PRUEBAS)


def guia_estilo() -> str:
    """Texto completo de la guía de estilo ATL-DES-004."""
    return (CARPETA_DOCUMENTOS / "04_guia_estilo_python.md").read_text(encoding="utf-8")


# Registro en el servidor, con la misma descripción que ve el modelo dentro del agente
servidor.tool(description=DESCRIPCIONES["listar_ficheros"], annotations=SOLO_LECTURA)(listar_ficheros)
servidor.tool(description=DESCRIPCIONES["leer_fichero"], annotations=SOLO_LECTURA)(leer_fichero)
servidor.tool(description=DESCRIPCIONES["comprobar_estilo"], annotations=SOLO_LECTURA)(comprobar_estilo)
servidor.tool(description=DESCRIPCIONES["calcular_tarifa"], annotations=SOLO_LECTURA)(calcular_tarifa)
servidor.tool(description=DESCRIPCIONES["buscar_documentacion"],
              annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))(buscar_documentacion)
servidor.tool(
    description=(f"{DESCRIPCIONES['ejecutar_pruebas']} Acción con efectos: requiere confirmación humana "
                 f"(desactivada salvo {VARIABLE_PERMISO_PRUEBAS}=1)."),
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True,
                                open_world_hint=False),
)(ejecutar_pruebas)
servidor.resource("devassist://guia-estilo", mime_type="text/markdown")(guia_estilo)


if __name__ == "__main__":
    servidor.run()  # transporte stdio
