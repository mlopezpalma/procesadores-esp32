"""Pruebas del servidor iperf3 mínimo (capítulo 40) y de caudal.py.

La lectura del JSON de iperf3 se prueba siempre. La prueba de extremo
a extremo usa el iperf3 de verdad si está en el PATH o en la variable
IPERF3; si no, se salta.
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "wifi"))

import caudal  # noqa: E402
import iperf3_mini  # noqa: E402

INFORME = {"end": {"sum_sent": {"bits_per_second": 12.5e6},
                   "sum_received": {"bits_per_second": 12.0e6}}}


def test_lectura_del_json():
    r = caudal.mbit_s(INFORME)
    assert r == {"emisor": 12.5, "receptor": 12.0}
    assert caudal.eficiencia(12.0, 48.0) == pytest.approx(0.25)


@pytest.mark.parametrize("inverso", [False, True])
def test_extremo_a_extremo(inverso):
    if not caudal.buscar_iperf3():
        pytest.skip("iperf3 no está instalado")
    escucha = iperf3_mini.servidor(0)
    puerto = escucha.getsockname()[1]
    resultado = {}
    hilo = threading.Thread(
        target=lambda: resultado.update(iperf3_mini.una_prueba(escucha)))
    hilo.start()
    try:
        r = caudal.medir("127.0.0.1", 1, inverso, puerto)
    finally:
        hilo.join(10)
        escucha.close()
    assert resultado["inverso"] is inverso
    assert r["receptor"] > 1          # en local, mucho más de 1 Mbit/s
    assert resultado["bytes"] > 0
