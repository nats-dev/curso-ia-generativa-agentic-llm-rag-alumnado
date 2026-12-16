"""Modelos de argumentos y descripciones de las herramientas de DevAssist (Práctica 9).

Lo que hay aquí es exactamente lo que ve el modelo: los nombres de los campos,
sus tipos cerrados, las restricciones y las descripciones. El contrato completo
de cada herramienta está en ``docs/contrato_herramientas.md``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TipoVehiculo = Literal["furgoneta", "rigido", "trailer", "frigorifico"]
Cliente = Literal["nortia", "frescamar", "hogarplus"]


class _Args(BaseModel):
    # Un campo que el modelo se invente es un error, no algo que se ignore en silencio
    model_config = ConfigDict(extra="forbid")


class ArgsBuscarDoc(_Args):
    consulta: str = Field(min_length=3, max_length=300,
                          description="Palabras clave del tema, en español. Ejemplo: «longitud máxima de línea»")


class ArgsListarFicheros(_Args):
    pass


class ArgsLeerFichero(_Args):
    ruta: str = Field(max_length=200, pattern=r"^[A-Za-z0-9_\-/]+\.py$",
                      description="Ruta relativa de un fichero .py dentro del repositorio de Atlántica. "
                                  "Ejemplo: tarifas/calculo.py")


class ArgsComprobarEstilo(_Args):
    codigo: str = Field(min_length=1, max_length=20000,
                        description="Código Python a revisar: pega aquí el contenido leído con leer_fichero")


class ArgsCalcularTarifa(_Args):
    tipo: TipoVehiculo = Field(description="Tipo de vehículo")
    km: float = Field(gt=0, le=5000, description="Kilómetros del envío (mayor que 0)")
    kg: float = Field(ge=0, le=40000, description="Peso del envío en kilogramos")
    cliente: Cliente | None = Field(default=None, description="Cliente con descuento; null si no aplica")
    urgente: bool = Field(default=False, description="true si el envío es urgente (recargo del 25 %)")


class ArgsEjecutarPruebas(_Args):
    codigo_pruebas: str = Field(min_length=10, max_length=20000,
                                description="Fichero pytest completo, con al menos una función def test_...")

    @field_validator("codigo_pruebas")
    @classmethod
    def _tiene_pruebas(cls, valor: str) -> str:
        if "def test_" not in valor:
            raise ValueError("debe contener al menos una función def test_...")
        return valor


DESCRIPCIONES = {
    "buscar_documentacion": (
        "Busca reglas en la documentación interna de Atlántica (guía de estilo ATL-DES-004, arquitectura, "
        "política de IA). Úsala para citar la norma que aplica. No la uses para leer código."),
    "listar_ficheros": (
        "Lista los ficheros Python del repositorio de Atlántica. Úsala solo si no conoces la ruta exacta."),
    "leer_fichero": (
        "Lee un fichero Python del repositorio (solo lectura). Úsala antes de revisar o probar código: "
        "nunca supongas su contenido."),
    "comprobar_estilo": (
        "Comprueba de forma determinista el código frente a la guía de estilo y devuelve los incumplimientos "
        "con línea y regla. Es la fuente de verdad sobre si el código cumple: no lo decidas tú."),
    "calcular_tarifa": (
        "Calcula el importe con el código actual de tarifas/calculo.py. Úsala SIEMPRE para el valor esperado "
        "de una prueba o cualquier importe: nunca calcules precios de cabeza."),
    "ejecutar_pruebas": (
        "Ejecuta un fichero pytest sobre una copia aislada del repositorio y devuelve si pasan. Úsala solo "
        "si la persona pide ejecutar las pruebas."),
}
