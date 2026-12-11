"""Pruebas del decodificador TM1637 (capítulo 33).

Ida y vuelta (dígitos -> traza -> decodificador -> mismos dígitos),
orden de bits LSB primero y fallos inyectados: TM1637 que no
contesta, byte cortado, trama sin STOP y dirección fuera de rango.
Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decodificadores import errores  # noqa: E402
from decodificadores.__main__ import main as cli  # noqa: E402
from decodificadores.senal import guardar_csv  # noqa: E402
from decodificadores.tm1637 import (  # noqa: E402
    SEGMENTOS, DecodificadorTM1637, digitos_de, senal_tm1637,
    tramas_mostrar)

F = 100e3           # CLK a 100 kHz, como el proyecto 33b
FS = 4e6            # 40 muestras por bit


def decodificar(tramas, **kw):
    traza = senal_tm1637(tramas, F, FS, **kw)
    return DecodificadorTM1637().decodificar(traza)


def test_lsb_primero():
    # 0x40 = 0100 0000: con LSB primero, el 1 es el 7.º bit enviado
    traza = senal_tm1637([b"\x40"], F, FS)
    clk, dio = traza.canales["CLK"], traza.canales["DIO"]
    leidos = [dio[i] for i in range(1, traza.n)
              if clk[i - 1] == 0 and clk[i] == 1]
    assert leidos[:9] == [0, 0, 0, 0, 0, 0, 1, 0, 0]   # 8 bits y el ACK


@pytest.mark.parametrize("cifras", ["1234", "0000", "9876", "2026"])
def test_ida_y_vuelta(cifras):
    segs = bytes(SEGMENTOS[int(c)] for c in cifras)
    ev = decodificar(tramas_mostrar(segs, brillo=3))
    assert not errores(ev)
    assert digitos_de(ev) == {i: s for i, s in enumerate(segs)}
    control = [e for e in ev if e.tipo == "control"]
    assert control
    assert control[0].extra == {"encendida": True, "brillo": 3}
    assert [e.tipo for e in ev].count("start") == 3


def test_punto_de_los_dos_puntos():
    # el bit 7 del segundo dígito enciende los dos puntos de un reloj
    segs = bytes([SEGMENTOS[1], SEGMENTOS[2] | 0x80,
                  SEGMENTOS[3], SEGMENTOS[4]])
    assert digitos_de(decodificar(tramas_mostrar(segs)))[1] == 0xDB


def test_sin_ack():
    ev = decodificar(tramas_mostrar(b"\x3f\x06"), sin_ack_en=(1, 0))
    assert any("no contesta" in e.error for e in errores(ev))


def test_byte_cortado():
    ev = decodificar([b"\x40", b"\xc0\x3f"], cortar=(1, 5))
    assert any("cortado tras 5 bits" in e.error for e in errores(ev))


def test_direccion_fuera_de_rango():
    ev = decodificar([b"\x40", b"\xc7\x3f"])
    assert any("fuera de 0-5" in e.error for e in errores(ev))


def test_trama_sin_stop():
    traza = senal_tm1637(tramas_mostrar(b"\x3f"), F, FS)
    n = traza.n - int(4 / F * FS)       # se corta antes del STOP
    traza.canales = {k: v[:n] for k, v in traza.canales.items()}
    ev = DecodificadorTM1637().decodificar(traza)
    assert any(e.error == "trama sin STOP" for e in ev)


def test_jitter_tolerado():
    segs = bytes(SEGMENTOS[c] for c in (4, 2, 0, 7))
    ev = decodificar(tramas_mostrar(segs), jitter=0.4e-6, semilla=3)
    assert not errores(ev) and len(digitos_de(ev)) == 4


def test_linea_de_ordenes(tmp_path, capsys):
    ruta = tmp_path / "tm.csv"
    traza = senal_tm1637(tramas_mostrar(b"\x06\x5b"), F, FS)
    guardar_csv(traza, str(ruta))
    assert cli(["tm1637", str(ruta)]) == 0
    assert "control" in capsys.readouterr().out
