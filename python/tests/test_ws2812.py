"""Pruebas del decodificador WS2812 (capítulo 16).

Ida y vuelta de colores, márgenes de la hoja de datos (±150 ns) y
fallos: pulsos ambiguos y pausas del emisor que parten la imagen.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decodificadores import errores, valores  # noqa: E402
from decodificadores.ws2812 import (DecodificadorWS2812,  # noqa: E402
                                    bits_ws2812, senal_ws2812)

FS = 40e6           # 25 ns por muestra
COLORES = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (18, 52, 86)]


def grb(colores):
    return bytes(x for r, g, b in colores for x in (g, r, b))


def test_orden_grb_y_msb_primero():
    b = bits_ws2812([(0x80, 0x01, 0x00)])
    assert b[:8] == [0, 0, 0, 0, 0, 0, 0, 1]      # G = 0x01
    assert b[8:16] == [1, 0, 0, 0, 0, 0, 0, 0]    # R = 0x80


def test_ida_y_vuelta():
    ev = DecodificadorWS2812().decodificar(senal_ws2812(COLORES, FS))
    assert valores(ev) == grb(COLORES) and not errores(ev)
    assert [e.extra["leds"] for e in ev if e.tipo == "reset"] == [4]


def test_dos_imagenes():
    ev = DecodificadorWS2812().decodificar(
        senal_ws2812(COLORES, FS, imagenes=2))
    assert valores(ev) == grb(COLORES) * 2


def test_tiempos_del_rmt_a_8_mhz():
    # los del proyecto 16a: 3/7 y 6/4 ticks de 125 ns
    tr = senal_ws2812(COLORES, FS, t0h=0.375e-6, t0l=0.875e-6,
                      t1h=0.75e-6, t1l=0.5e-6)
    ev = DecodificadorWS2812().decodificar(tr)
    assert valores(ev) == grb(COLORES) and not errores(ev)


@pytest.mark.parametrize("t1h", [0.58e-6, 0.62e-6])
def test_pulso_ambiguo(t1h):
    tr = senal_ws2812(COLORES, FS, t1h=t1h)
    assert any("ni 0 ni 1" in e.error
               for e in errores(DecodificadorWS2812().decodificar(tr)))


def test_periodo_demasiado_largo():
    tr = senal_ws2812(COLORES, FS, hueco_en_bit=5, hueco=5e-6)
    assert any("periodo" in e.error
               for e in errores(DecodificadorWS2812().decodificar(tr)))


def test_pausa_de_60_us_parte_la_imagen():
    # una interrupción de 60 µs: los LED la toman como reinicio
    tr = senal_ws2812(COLORES, FS, hueco_en_bit=30, hueco=60e-6)
    ev = DecodificadorWS2812().decodificar(tr)
    assert any("múltiplo de 24" in e.error for e in errores(ev))
