from __future__ import annotations

import sys

import pytest

import prueba_carga


def test_prueba_de_carga_exige_fin_de_franja(monkeypatch, capsys):
    monkeypatch.setattr(prueba_carga, "URL", "http://localhost:8080/v1")
    monkeypatch.setattr(sys, "argv", ["prueba_carga.py"])

    assert prueba_carga.main() == 2
    assert "No se lanza la prueba" in capsys.readouterr().out


def test_prueba_de_carga_exige_url_del_servidor(monkeypatch, capsys):
    monkeypatch.setattr(prueba_carga, "URL", "")
    monkeypatch.setattr(sys, "argv", ["prueba_carga.py", "--hasta", "23:59"])

    assert prueba_carga.main() == 2
    assert "SERVIDOR_CURSO_URL" in capsys.readouterr().out


def test_hora_limite_rechaza_hora_invalida():
    with pytest.raises(ValueError, match="entre"):
        prueba_carga.hora_limite("25:10")


def test_p95_con_muestras_pequenas_no_escoge_la_menor(monkeypatch):
    def peticion_falsa(_cliente, _modelo, indice, _max_tokens, _limite):
        return {"ok": True, "seg": float(indice + 1), "tokens": 10}

    monkeypatch.setattr(prueba_carga, "una_peticion", peticion_falsa)
    fila = prueba_carga.ejecutar_nivel(object(), "qwen3:8b", 1, 2, 100, 2, None)

    assert fila["lat_p95_s"] == 1.95
