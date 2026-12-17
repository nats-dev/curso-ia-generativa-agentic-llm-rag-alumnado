"""Práctica 11 · Modelo del proceso AS-IS / TO-BE y del backlog de DevAssist con el código de la sesión.

Usa ``Proceso``/``Paso`` (ejercicio 1) y ``Historia``/``priorizar``/``planificar_sprints`` (ejercicio 4)
para generar las tablas y diagramas de ``docs/proceso_as_is_to_be.md`` y ``docs/backlog_asistente.md``:

    python equipos/e1_devassist/evals/proceso_backlog_p11.py

Comprueba además que el TO-BE no tiene avisos de diseño. Los tiempos son estimaciones del equipo
(ver «Supuestos» en el documento del proceso), no mediciones.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
CARPETA_EJERCICIOS = RAIZ / "sesion_11_automatizacion_asistentes" / "ejercicios"
if str(CARPETA_EJERCICIOS) not in sys.path:
    sys.path.insert(0, str(CARPETA_EJERCICIOS))

from s11_ej1_proceso import Paso, Proceso, a_mermaid, avisos, comparar  # noqa: E402
from s11_ej4_backlog import Historia, a_markdown, planificar_sprints, priorizar  # noqa: E402

REVISORA = "Persona revisora"

AS_IS = Proceso("Revisión de una merge request y escritura de sus pruebas (hoy)", [
    Paso("Recibir la merge request e identificar fichero y función", REVISORA, "manual", 3),
    Paso("Abrir el diff y leer el código relacionado", REVISORA, "manual", 15),
    Paso("Localizar las reglas de estilo y arquitectura aplicables", REVISORA, "manual", 10),
    Paso("Revisar tipos, nombres, errores y convenciones", REVISORA, "manual", 20),
    Paso("Determinar casos normales, límites y errores", REVISORA, "manual", 15),
    Paso("Escribir las pruebas pytest", REVISORA, "manual", 20),
    Paso("Ejecutar las pruebas y observar el resultado", REVISORA, "manual", 10),
    Paso("Interpretar fallos y ajustar las pruebas", REVISORA, "manual", 10),
    Paso("Redactar y publicar los comentarios de revisión", REVISORA, "manual", 5, control_humano=True),
])

TO_BE = Proceso("Revisión de una merge request con DevAssist", [
    Paso("Indicar fichero, función y objetivo de la revisión", REVISORA, "manual", 3),
    Paso("Leer el fichero solicitado dentro del repositorio permitido", "Herramienta leer_fichero",
         "automatico", 1),
    Paso("Recuperar la guía de estilo y la arquitectura aplicables", "RAG de DevAssist", "automatico", 1),
    Paso("Contrastar el código con reglas deterministas y explicar hallazgos", "DevAssist", "ia", 2),
    Paso("Proponer casos y redactar pruebas pytest", "DevAssist", "ia", 3),
    Paso("Revisar hallazgos y código de pruebas; aprobar o rechazar su ejecución", REVISORA, "manual", 8,
         control_humano=True),
    Paso("Si se aprueba, ejecutar las pruebas en una copia temporal del código de referencia",
         "Herramienta ejecutar_pruebas", "automatico", 1),
    Paso("Resumir resultados y señalar fuentes y limitaciones", "DevAssist", "ia", 2),
    Paso("Validar la respuesta antes de trasladar comentarios a la merge request", REVISORA, "manual", 5,
         control_humano=True),
])

HISTORIAS = [
    Historia("DVA-01", "Revisar una función concreta", 10, 3, "M"),
    Historia("DVA-02", "Recuperar normas internas con RAG y fuentes", 9, 2, "M"),
    Historia("DVA-03", "Proponer pruebas pytest", 10, 3, "M"),
    Historia("DVA-04", "Confirmar ejecución de pruebas", 9, 2, "M"),
    Historia("DVA-05", "Proteger datos y bloquear inyecciones", 10, 2, "M"),
    Historia("DVA-06", "Evaluar con el conjunto dorado", 9, 2, "M"),
    Historia("DVA-07", "Mostrar fuentes y límites", 8, 2, "M"),
    Historia("DVA-08", "Mantener memoria de sesión reiniciable", 6, 2, "S"),
    Historia("DVA-09", "Mostrar herramientas y resultados", 6, 2, "S"),
    Historia("DVA-10", "Importar una MR desde GitLab", 5, 3, "C"),
    Historia("DVA-11", "Aprobar o fusionar MRs automáticamente", 2, 5, "W"),
]

# Capacidad estimada por sesión (puntos): la 14 es más corta porque acaba en el Demo Day
CAPACIDADES = {12: 8, 13: 8, 14: 5}


def plan_de_sprints(historias: list[Historia]) -> dict[int, list[str]]:
    """Sprints de capacidad distinta: se planifica sesión a sesión con lo que va quedando."""
    plan: dict[int, list[str]] = {}
    pendientes = list(historias)
    for sesion, capacidad in CAPACIDADES.items():
        sprint = (planificar_sprints(pendientes, capacidad, max_sprints=1) or [[]])[0]
        plan[sesion] = sprint
        pendientes = [h for h in pendientes if h.id not in sprint]
    return plan


def fuera_del_plan(historias: list[Historia], plan: dict[int, list[str]]) -> list[str]:
    planificadas = {id_ for sprint in plan.values() for id_ in sprint}
    return [h.id for h in priorizar(historias) if h.id not in planificadas]


def main() -> None:
    assert avisos(TO_BE) == [], avisos(TO_BE)
    c = comparar(AS_IS, TO_BE)
    print("## Comparación\n")
    print("| Antes (min) | Después (min) | Ahorro (min) | Ahorro (%) | Pasos de IA | Controles humanos |")
    print("| ---: | ---: | ---: | ---: | ---: | ---: |")
    print(f"| {c['antes']:g} | {c['despues']:g} | {c['ahorro_minutos']:g} | {c['ahorro_porcentaje']} % | "
          f"{c['pasos_ia']} | {c['controles_humanos']} |")
    print(f"\nAvisos del TO-BE: {avisos(TO_BE)}")
    for proceso in (AS_IS, TO_BE):
        print(f"\n### {proceso.nombre}\n\n```mermaid\n{a_mermaid(proceso)}\n```")

    print("\n## Backlog priorizado\n")
    print(a_markdown(HISTORIAS))
    esfuerzo = {h.id: h.esfuerzo for h in HISTORIAS}
    plan = plan_de_sprints(HISTORIAS)
    print("\n## Plan de sprints\n")
    for sesion, sprint in plan.items():
        carga = sum(esfuerzo[i] for i in sprint)
        print(f"- Sesión {sesion} (capacidad {CAPACIDADES[sesion]}): {', '.join(sprint)} · carga {carga}")
    print(f"- Fuera del plan: {', '.join(fuera_del_plan(HISTORIAS, plan))}")


if __name__ == "__main__":
    main()
