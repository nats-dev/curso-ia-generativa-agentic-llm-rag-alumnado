"""Práctica 10 · Reto 2: matriz de decisión tecnológica ponderada de DevAssist (ejercicio 4 de la sesión 10).

Las funciones son las del ejercicio 4 (``s10_ej4_matriz_decision.py``); se copian aquí para que el entregable
del equipo no dependa de la carpeta de ejercicios de cada persona. Los pesos y las puntuaciones se justifican
en ``docs/matriz_decision.md`` (necesidades de Atlántica y resultados de ``evals/resultados_p10_comparativa.json``).

    python equipos/e1_devassist/evals/matriz_decision_p10.py
"""

from __future__ import annotations

from dataclasses import dataclass

CRITERIOS = {
    "simplicidad": "Menos piezas y dependencias",
    "control": "Control fino del flujo y del prompt",
    "depuracion": "Facilidad para trazar y depurar",
    "rag": "Soporte para ingesta y recuperación",
    "multiagente": "Soporte para flujos con estado y varios agentes",
    "ecosistema": "Integraciones, documentación y comunidad",
    "estabilidad": "Estabilidad de la API entre versiones",
}


@dataclass
class Opcion:
    nombre: str
    puntuaciones: dict[str, int]  # criterio → 1 a 5


def normalizar_pesos(pesos: dict[str, float]) -> dict[str, float]:
    if any(peso < 0 for peso in pesos.values()):
        raise ValueError("Los pesos no pueden ser negativos")
    total = sum(pesos.values())
    if total == 0:
        raise ValueError("La suma de los pesos no puede ser 0")
    return {criterio: round(peso / total, 4) for criterio, peso in pesos.items()}


def puntuar(opcion: Opcion, pesos: dict[str, float]) -> float:
    total = 0.0
    for criterio, peso in normalizar_pesos(pesos).items():
        if peso == 0:
            continue
        if criterio not in opcion.puntuaciones:
            raise ValueError(f"{opcion.nombre}: falta la puntuación de {criterio}")
        valor = opcion.puntuaciones[criterio]
        if not 1 <= valor <= 5:
            raise ValueError(f"{opcion.nombre}: la puntuación de {criterio} debe estar entre 1 y 5 (es {valor})")
        total += peso * valor
    return round(total, 2)


def ranking(opciones: list[Opcion], pesos: dict[str, float]) -> list[tuple[str, float]]:
    return sorted(((o.nombre, puntuar(o, pesos)) for o in opciones), key=lambda par: (-par[1], par[0]))


def tabla(opciones: list[Opcion], pesos: dict[str, float]) -> str:
    normalizados = normalizar_pesos(pesos)
    lineas = ["| Criterio | Peso | " + " | ".join(o.nombre for o in opciones) + " |",
              "|---|---|" + "---|" * len(opciones)]
    for criterio, peso in normalizados.items():
        if peso == 0:
            continue
        valores = " | ".join(str(o.puntuaciones.get(criterio, "—")) for o in opciones)
        lineas.append(f"| {criterio} | {peso:.2f} | {valores} |")
    lineas.append(f"| **Total** | 1.00 | {' | '.join(f'{puntuar(o, pesos):.2f}' for o in opciones)} |")
    return "\n".join(lineas)


# Pesos (1-5 antes de normalizar). Justificación en docs/matriz_decision.md, sección 2.
PESOS_DEVASSIST = {
    "simplicidad": 3,   # ATL-ARQ-005 §1: la lógica no depende de frameworks; equipo pequeño que lo mantiene
    "control": 4,       # pasarela Faro-IA, guardarraíles en capas y aprobación humana registrada (ATL-IA-003 §5)
    "depuracion": 4,    # ATL-ARQ-005 §1.4: observabilidad y trazas desde el inicio; modelo de 3B que falla a menudo
    "rag": 1,           # la tarea es revisar código: la recuperación solo cubre preguntas normativas y ya funciona
    "multiagente": 2,   # 3 roles y un bucle de corrección: útil, pero pequeño
    "ecosistema": 1,    # todo pasa por Faro-IA; no hay integraciones externas que aprovechar
    "estabilidad": 3,   # ATL-ARQ-005 §2: tecnología fuera de la pila estándar exige ADR y mantenimiento
}

# Puntuaciones (1-5). Evidencia en docs/matriz_decision.md, sección 3.
OPCIONES_DEVASSIST = [
    Opcion("Sin framework", {"simplicidad": 5, "control": 5, "depuracion": 3, "rag": 3, "multiagente": 2,
                             "ecosistema": 2, "estabilidad": 5}),
    Opcion("LangGraph", {"simplicidad": 3, "control": 4, "depuracion": 4, "rag": 2, "multiagente": 5,
                         "ecosistema": 4, "estabilidad": 3}),
    Opcion("LlamaIndex", {"simplicidad": 2, "control": 2, "depuracion": 2, "rag": 5, "multiagente": 3,
                          "ecosistema": 4, "estabilidad": 2}),
    Opcion("LangGraph + núcleo propio", {"simplicidad": 4, "control": 5, "depuracion": 5, "rag": 3, "multiagente": 5,
                                         "ecosistema": 4, "estabilidad": 4}),
]


if __name__ == "__main__":
    print(tabla(OPCIONES_DEVASSIST, PESOS_DEVASSIST))
    print("\nRanking:", ranking(OPCIONES_DEVASSIST, PESOS_DEVASSIST))
