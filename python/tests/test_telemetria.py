"""Pruebas del script de telemetría del capítulo 26 (sin placa).

El registro se genera con el modelo del motor en el mismo formato que manda
el proyecto 26b; el script lo lee, calcula las métricas y dibuja la figura.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from control.telemetria import leer_registro, main, registro_simulado, resumen  # noqa: E402


def test_registro_ida_y_vuelta():
    lineas = registro_simulado(10.0)
    d = leer_registro(["basura de arranque", "Lazo en el núcleo 1"] + lineas + ["después"])
    assert len(d["n"]) == 1000
    assert d["cabecera"]["kp"] == pytest.approx(0.6)
    assert d["t"][1] == pytest.approx(1e-3)
    m = resumen(d)
    assert m["sobreoscilacion"] < 5.0
    assert abs(m["error_final"]) < 0.1


def test_sin_muestras_es_error():
    with pytest.raises(ValueError):
        leer_registro(["# escalon 10 kp=1", "# fin"])


def test_linea_de_ordenes_simulada(tmp_path, capsys):
    salida = tmp_path / "escalon"
    assert main(["--simular", "--escalon", "8", "--salida", str(salida)]) == 0
    assert salida.with_suffix(".png").stat().st_size > 10_000
    assert main(["--archivo", str(salida.with_suffix(".csv")), "--salida", str(tmp_path / "otra")]) == 0
    assert "sobreoscilación" in capsys.readouterr().out
