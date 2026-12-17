"""Las tablas de docs/proceso_as_is_to_be.md y docs/backlog_asistente.md salen del modelo en código."""

from __future__ import annotations

import sys
from pathlib import Path

DIR_EQUIPO = Path(__file__).resolve().parents[1]
if str(DIR_EQUIPO / "evals") not in sys.path:
    sys.path.insert(0, str(DIR_EQUIPO / "evals"))

import proceso_backlog_p11 as p11  # noqa: E402


def test_to_be_sin_avisos_y_comparacion_del_documento() -> None:
    assert p11.avisos(p11.TO_BE) == []
    assert p11.comparar(p11.AS_IS, p11.TO_BE) == {
        "antes": 108, "despues": 26, "ahorro_minutos": 82, "ahorro_porcentaje": 75.9,
        "pasos_ia": 3, "controles_humanos": 2,
    }


def test_diagramas_coinciden_con_el_documento() -> None:
    documento = (DIR_EQUIPO / "docs" / "proceso_as_is_to_be.md").read_text(encoding="utf-8")
    assert p11.a_mermaid(p11.AS_IS) in documento
    assert p11.a_mermaid(p11.TO_BE) in documento


def test_plan_de_sprints_del_documento() -> None:
    plan = p11.plan_de_sprints(p11.HISTORIAS)
    assert plan == {
        12: ["DVA-05", "DVA-02", "DVA-04", "DVA-06"],
        13: ["DVA-07", "DVA-01", "DVA-03"],
        14: ["DVA-08", "DVA-09"],
    }
    assert p11.fuera_del_plan(p11.HISTORIAS, plan) == ["DVA-10", "DVA-11"]
    # Evaluación y seguridad son Must
    tipos_must = {"DVA-04", "DVA-05", "DVA-06", "DVA-07"}
    assert all(h.moscow == "M" for h in p11.HISTORIAS if h.id in tipos_must)
