"""Clasifica con el LLM los 6 casos del reto DevAssist y los compara con la ficha del equipo.

Uso (desde la raíz del repositorio del curso, con el entorno activado y Ollama arrancado):

    python sesion_01_introduccion_ia/ejercicios/clasificar_casos_reto.py

Imprime una tabla Markdown lista para pegar en «Discrepancias con el modelo».
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

PARADIGMAS = (
    "reglas_optimizacion",
    "ml_supervisado",
    "ml_no_supervisado",
    "deep_learning_vision",
    "ia_generativa",
    "agente",
)

SISTEMA = (
    "Eres un consultor experto en inteligencia artificial aplicada a empresas. "
    "Clasificas casos de uso según el paradigma técnico más adecuado y justificas en una frase."
)


class Clasificacion(BaseModel):
    paradigma: Literal[
        "reglas_optimizacion",
        "ml_supervisado",
        "ml_no_supervisado",
        "deep_learning_vision",
        "ia_generativa",
        "agente",
    ]
    tipo_modelo: str
    justificacion: str


CASOS = {
    "D1": "Comprobar en cada pull request que el código Python cumple la guía de estilo de la empresa "
    "(nombres, longitud de línea, docstrings, tipado) y bloquear la integración si no la cumple.",
    "D2": "Responder a las dudas de los desarrolladores sobre la guía de estilo y la arquitectura de "
    "referencia, citando el apartado del documento del que sale la respuesta.",
    "D3": "Generar pruebas unitarias para un módulo heredado de cálculo de tarifas a partir de sus reglas "
    "de negocio documentadas, ejecutarlas en un directorio aislado y entregar las que pasan.",
    "D4": "Predecir qué pull requests tienen más probabilidad de causar una incidencia en producción a "
    "partir del histórico de cambios (tamaño, ficheros tocados, autor, incidencias asociadas).",
    "D5": "Agrupar por similitud los miles de errores que aparecen en los logs de las aplicaciones para "
    "descubrir familias de fallos que nadie ha catalogado.",
    "D6": "Refactorizar automáticamente el módulo de cálculo de tarifas para que cumpla la guía de estilo "
    "y abrir el pull request con el cambio.",
}

EQUIPO = {
    "D1": "reglas_optimizacion",
    "D2": "ia_generativa",
    "D3": "agente",
    "D4": "ml_supervisado",
    "D5": "ml_no_supervisado",
    "D6": "agente",
}


def construir_prompt(caso: str) -> str:
    opciones = "\n".join(f"- {p}" for p in PARADIGMAS)
    return (
        f"Caso de uso de una empresa de logística:\n{caso}\n\n"
        f"Elige el paradigma de IA más adecuado entre estos:\n{opciones}\n\n"
        "Responde solo con un JSON con los campos: paradigma (uno de la lista), "
        "tipo_modelo (texto breve) y justificacion (una frase)."
    )


def main() -> None:
    print(llm.describir_configuracion(), file=sys.stderr)
    filas = []
    coincidencias = 0
    for id_caso, texto in CASOS.items():
        print(f"Clasificando {id_caso}...", file=sys.stderr)
        resultado = llm.estructurado(construir_prompt(texto), Clasificacion, sistema=SISTEMA)
        coincide = resultado.paradigma == EQUIPO[id_caso]
        coincidencias += coincide
        filas.append(
            f"| {id_caso} | `{EQUIPO[id_caso]}` | `{resultado.paradigma}` ({resultado.tipo_modelo}) | "
            f"{'Sí' if coincide else '**No**'} | Modelo: {resultado.justificacion} |"
        )

    print("| Caso | Equipo | Modelo | ¿Coincide? | Quién tiene razón y por qué |")
    print("| --- | --- | --- | --- | --- |")
    print("\n".join(filas))
    total = len(CASOS)
    print(f"\n**Coincidencia:** {coincidencias} de {total} ({coincidencias / total * 100:.1f} %).")


if __name__ == "__main__":
    main()
