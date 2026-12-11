"""Pruebas de las soluciones con código de los capítulos 57 y 58."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "python"))
sys.path.insert(0, str(REPO / "soluciones" / "57-e9-alarma-histeresis"))
sys.path.insert(0, str(REPO / "soluciones" / "58-e11-panel-alarma"))

from alarma import Alarma  # noqa: E402
from esp32pc import Medida  # noqa: E402
from panel_alarma import ModeloConAlarma  # noqa: E402


def test_alarma_con_histeresis():
    a = Alarma(45, 43)
    temps = [44, 45.5, 44.9, 45.2, 43.5, 42.9, 45.1]
    avisos = [a.nueva(Medida(0, t)) for t in temps]
    assert avisos == [None, "ALARMA", None, None, None, "fin",
                      "ALARMA"]
    with pytest.raises(ValueError):
        Alarma(40, 41)


def test_panel_con_alarma():
    m = ModeloConAlarma(30, 29, reloj=lambda: 0)
    for t in (28, 31, 30.5, 28.5):
        m.procesar("medida", Medida(0, t))
    assert [r.split("] ")[1] for r in m.registro] == [
        "ALARMA: 31,00 °C", "fin: 28,50 °C"]
    assert m.texto_alarma() == ""


def test_transporte_archivo(tmp_path):
    sys.path.insert(0, str(REPO / "soluciones" /
                           "57-e12-transporte-archivo"))
    from archivo import TransporteArchivo
    from esp32pc.registro import RegistroCsv
    ruta = tmp_path / "s.csv"
    with RegistroCsv(ruta) as r:
        for k in range(4):
            r.anotar(Medida(k * 100, 20.0 + k, t_pc=1000 + k * 0.2))
    t0 = time.monotonic()
    with TransporteArchivo(str(ruta), velocidad=2) as t:
        temps = [t.siguiente(2).temp for _ in range(4)]
    assert temps == [20, 21, 22, 23]
    assert 0.25 < time.monotonic() - t0 < 1.5   # 0,6 s / 2 = 0,3 s
    with pytest.raises(ValueError):
        TransporteArchivo(str(ruta), velocidad=0)
