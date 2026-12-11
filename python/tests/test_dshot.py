"""Pruebas del decodificador DShot (capítulo 28).

  1. CRC y campos de la trama, con la forma de DShotRMT 0.9.5;
  2. ida y vuelta: generar la señal y decodificarla, en los cuatro modos,
     con línea normal e invertida (bidireccional) y con los tiempos
     truncados a ticks de 125 ns como hace el RMT a 8 MHz;
  3. fallos inyectados: CRC malo, trama corta y reloj fuera de tolerancia.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decodificadores import DECODIFICADORES, errores  # noqa: E402
from decodificadores.dshot import (DecodificadorDShot, acelerador_porcentaje,  # noqa: E402
                                   campos, crc_dshot, senal_dshot, tiempos,
                                   trama, valores_dshot)


def test_registrado_en_la_linea_de_ordenes():
    assert DECODIFICADORES["dshot"] is DecodificadorDShot


def test_crc_a_mano():
    # 1046 sin telemetría: d = 1046<<1 = 0x82C; 0x82C ^ 0x82 ^ 0x8 = 0x8A6 -> 6
    assert crc_dshot(1046 << 1) == 0x6
    assert trama(1046) == 0x82C6
    assert crc_dshot(1046 << 1, invertido=True) == 0x9
    assert trama(0) == 0x0000


def test_campos():
    c = campos(trama(48, telemetria=True))
    assert c == {"valor": 48, "telemetria": 1, "crc": c["crc"],
                 "tipo": "acelerador", "crc_ok": True}
    assert campos(trama(21))["tipo"] == "orden"
    assert campos(trama(0))["tipo"] == "parar"
    assert not campos(trama(1000) ^ 0x1)["crc_ok"]
    with pytest.raises(ValueError):
        trama(2048)


def test_porcentaje_como_dshotrmt():
    assert acelerador_porcentaje(0) == 48
    assert acelerador_porcentaje(100) == 2047
    assert acelerador_porcentaje(50) == 1047


def test_tiempos_truncados_a_ticks():
    bit, t1, t0 = tiempos(600, tick_us=0.125)
    assert (bit, t1, t0) == (1.625, 1.25, 0.625)
    bit, t1, t0 = tiempos(300, tick_us=0.125)
    assert (bit, t1, t0) == (3.25, 2.5, 1.25)


@pytest.mark.parametrize("modo", [150, 300, 600, 1200])
@pytest.mark.parametrize("invertida", [False, True])
def test_ida_y_vuelta(modo, invertida):
    vals = [0, 7, 48, 1046, 2047]
    palabras = [trama(v, bidireccional=invertida) for v in vals]
    tr = senal_dshot(palabras, modo, 64e6, invertida=invertida)
    ev = DecodificadorDShot(modo, bidireccional=invertida).decodificar(tr)
    assert not errores(ev)
    assert valores_dshot(ev) == vals


def test_ida_y_vuelta_con_ticks_del_rmt_y_jitter():
    vals = list(range(48, 2048, 199))
    tr = senal_dshot([trama(v) for v in vals], 600, 80e6, tick_us=0.125,
                     jitter=20e-9, semilla=3)
    ev = DecodificadorDShot(600).decodificar(tr)
    assert not errores(ev)
    assert valores_dshot(ev) == vals


def test_crc_malo_detectado():
    tr = senal_dshot([trama(1000) ^ 0x1], 600, 48e6)
    ev = DecodificadorDShot(600).decodificar(tr)
    assert len(ev) == 1 and ev[0].error == "CRC malo"


def test_trama_corta():
    # una trama de 16 bits seguida de un trozo que pierde bits: se corta a 12
    tr = senal_dshot([trama(500)], 600, 48e6)
    s = tr.canales["DSHOT"]
    corte = int(tr.fs * (20e-6 + 12 * 1.67e-6))
    tr.canales["DSHOT"] = s[:corte] + [0] * (len(s) - corte)
    ev = DecodificadorDShot(600).decodificar(tr)
    assert ev[0].error == "trama de 12 bits"


def test_reloj_fuera_de_tolerancia():
    tr = senal_dshot([trama(500)], 600, 48e6, error_reloj=0.4)
    ev = DecodificadorDShot(600).decodificar(tr)
    assert errores(ev)
    # un 5 % de error de reloj sí se tolera
    tr = senal_dshot([trama(500)], 600, 48e6, error_reloj=0.05)
    assert valores_dshot(DecodificadorDShot(600).decodificar(tr)) == [500]
