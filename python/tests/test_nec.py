"""Pruebas del decodificador NEC (capítulo 16).

Ida y vuelta (órdenes -> traza -> decodificador -> mismas órdenes),
repetición, NEC extendido, portadora de 38 kHz y fallos inyectados.
Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decodificadores import errores  # noqa: E402
from decodificadores.nec import (  # noqa: E402
    DecodificadorNEC, bits_nec, senal_nec)

FS = 200e3          # 5 µs por muestra: sobra para pulsos de 560 µs


def ordenes(ev):
    return [(e.extra["direccion"], e.valor) for e in ev
            if e.tipo == "orden" and not e.error]


def test_bits_lsb_primero_e_inversos():
    b = bits_nec(0x01, 0x80)
    assert b[:8] == [1, 0, 0, 0, 0, 0, 0, 0]       # 0x01, LSB primero
    assert b[8:16] == [0, 1, 1, 1, 1, 1, 1, 1]     # ~0x01 = 0xFE
    assert b[16:24] == [0, 0, 0, 0, 0, 0, 0, 1]    # 0x80
    assert sum(b) == 16           # cada byte y su inverso: 8 unos


@pytest.mark.parametrize("orden", [0x00, 0x45, 0xA5, 0xFF])
def test_ida_y_vuelta(orden):
    ev = DecodificadorNEC().decodificar(senal_nec([(0x10, orden)], FS))
    assert ordenes(ev) == [(0x10, orden)] and not errores(ev)


def test_todas_las_ordenes_seguidas():
    tramas = [(0x00, o) for o in range(0, 256, 17)]
    ev = DecodificadorNEC().decodificar(senal_nec(tramas, FS))
    assert ordenes(ev) == tramas


def test_repeticion():
    ev = DecodificadorNEC().decodificar(
        senal_nec([(0x04, 0x08)], FS, repeticiones=3))
    assert [e.tipo for e in ev].count("repeticion") == 3


def test_extendida():
    tr = senal_nec([(0xBEEF, 0x12)], FS, extendida=True)
    ev = DecodificadorNEC(extendida=True).decodificar(tr)
    assert ordenes(ev) == [(0xBEEF, 0x12)]
    # sin modo extendido, la dirección sin inverso es un error
    assert errores(DecodificadorNEC().decodificar(tr))


def test_portadora_38khz():
    tr = senal_nec([(0x20, 0x33)], 2e6, portadora=True)
    ev = DecodificadorNEC(portadora=True).decodificar(tr)
    assert ordenes(ev) == [(0x20, 0x33)]


@pytest.mark.parametrize("escala", [0.85, 1.15])
def test_reloj_desviado_15_por_ciento(escala):
    ev = DecodificadorNEC().decodificar(
        senal_nec([(0x01, 0x02)], FS, escala=escala))
    assert ordenes(ev) == [(0x01, 0x02)]


def test_reloj_desviado_40_por_ciento_falla():
    ev = DecodificadorNEC().decodificar(
        senal_nec([(0x01, 0x02)], FS, escala=1.4))
    assert not ordenes(ev)


def test_inverso_de_la_orden_malo():
    tr = senal_nec([(0x00, 0x45)], FS, bits_mal={24: 1 - (0xBA & 1)})
    ev = DecodificadorNEC().decodificar(tr)
    assert any("orden" in e.error for e in errores(ev))


def test_trama_incompleta():
    tr = senal_nec([(0x00, 0x45)], FS, cortar_tras_bits=20)
    ev = DecodificadorNEC().decodificar(tr)
    assert any("incompleta" in e.error for e in errores(ev))
