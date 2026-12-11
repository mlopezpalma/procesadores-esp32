"""Pruebas del decodificador CAN: tramas estándar y extendidas,
relleno, CRC-15, ACK, arbitraje y fallos inyectados (capítulo 15).
Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decodificadores import errores  # noqa: E402
from decodificadores.can import (  # noqa: E402
    DecodificadorCAN, TramaCAN, arbitraje, bits_sin_relleno,
    bits_trama, crc15, longitud_trama, rellenar, senal_can, tramas_de)

BR = 500e3
FS = 16 * BR


def decodifica(tramas, **kw):
    tr = senal_can(tramas, BR, FS, **kw)
    return DecodificadorCAN(BR).decodificar(tr)


def aleatorias(n, semilla, extendida=False):
    rng = random.Random(semilla)
    out = []
    for _ in range(n):
        ident = rng.randrange(1 << (29 if extendida else 11))
        n = rng.randrange(9)
        datos = bytes(rng.randrange(256) for _ in range(n))
        out.append(TramaCAN(ident, datos, extendida))
    return out


# ------------------------------------------------- piezas sueltas

def test_crc15_detecta_cualquier_bit_cambiado():
    base = bits_sin_relleno(TramaCAN(0x123, b"\x11\x22\x33"))
    c = crc15(base)
    for k in range(len(base)):
        otra = base.copy()
        otra[k] ^= 1
        assert crc15(otra) != c


def test_crc15_de_mensaje_mas_crc_es_cero():
    base = bits_sin_relleno(TramaCAN(0x7FF, b"\xAA" * 8))
    c = crc15(base)
    assert crc15(base + [(c >> k) & 1 for k in range(14, -1, -1)]) == 0


def test_relleno_nunca_deja_seis_iguales():
    for t in aleatorias(40, 1) + [TramaCAN(0, b"\x00" * 8),
                                  TramaCAN(0x7FF, b"\xFF" * 8)]:
        bits = bits_trama(t)[:-10]          # sin delimitadores ni EOF
        racha = max(len(r) for r in
                    "".join(map(str, bits)).replace("01", "0 1")
                    .replace("10", "1 0").split())
        assert racha <= 5


def test_relleno_de_ceros_seguidos():
    out, pos = rellenar([0] * 10)
    assert out == [0] * 5 + [1] + [0] * 5 + [1]
    assert pos == [5, 11]


def test_longitudes_sin_relleno():
    # 47 bits fijos (estándar), 67 (extendida), más 8 por byte
    for n in range(9):
        t = TramaCAN(0x555, bytes(n))
        sin = len(bits_sin_relleno(t)) + 15 + 3 + 7 + 3
        assert sin == longitud_trama(n, peor=False)


def test_peor_caso_de_relleno_no_se_supera():
    rng = random.Random(7)
    for _ in range(300):
        n = rng.randrange(9)
        ext = rng.random() < 0.5
        t = TramaCAN(rng.randrange(1 << (29 if ext else 11)),
                     bytes(rng.choice([0, 0xFF, rng.randrange(256)])
                           for _ in range(n)), ext)
        assert len(bits_trama(t)) + 3 <= longitud_trama(n, ext)


# ------------------------------------------------- ida y vuelta

@pytest.mark.parametrize("extendida", [False, True])
def test_ida_y_vuelta(extendida):
    tramas = aleatorias(15, 3, extendida)
    ev = decodifica(tramas)
    assert not errores(ev)
    assert tramas_de(ev) == [(t.id, t.datos) for t in tramas]


def test_trama_remota():
    ev = decodifica([TramaCAN(0x321, rtr=True, dlc=4)])
    ids = [e for e in ev if e.tipo == "id"]
    assert ids[0].extra["rtr"] and not errores(ev)


def test_error_de_reloj_pequeno_se_resincroniza():
    # 0,5 % de diferencia de reloj: la resincronización en cada
    # flanco recesivo -> dominante lo absorbe
    tramas = aleatorias(6, 5)
    for e in (+0.005, -0.005):
        ev = decodifica(tramas, error_reloj=e)
        assert tramas_de(ev) == [(t.id, t.datos) for t in tramas]


def test_velocidad_equivocada_da_errores():
    tr = senal_can(aleatorias(3, 8), 250e3, FS)
    ev = DecodificadorCAN(BR).decodificar(tr)
    assert errores(ev) or not tramas_de(ev)


# ------------------------------------------------------- fallos

def test_sin_ack_se_detecta():
    ev = decodifica([TramaCAN(0x100, b"\x01")], ack=False)
    err = errores(ev)
    assert len(err) == 1 and "sin ACK" in err[0].error


def test_crc_mal_se_detecta():
    ev = decodifica(aleatorias(3, 11), crc_malo={1})
    err = errores(ev)
    assert len(err) == 1 and "CRC mal" in err[0].error


def test_error_de_relleno_y_bandera():
    tramas = [TramaCAN(0x000, b"\x00\x00"), TramaCAN(0x0AB, b"\x55")]
    ev = decodifica(tramas, relleno_malo={0})
    tipos = [e.tipo for e in ev]
    assert "relleno" in tipos and "bandera-error" in tipos
    # la trama siguiente se lee bien tras el delimitador de error
    assert tramas_de(ev) == [(0x0AB, b"\x55")]


# ------------------------------------------------------ arbitraje

def test_arbitraje_gana_el_identificador_menor():
    ganador, bit = arbitraje([TramaCAN(0x125), TramaCAN(0x123)])
    assert ganador == 1
    # 0x123 = 001 0010 0011 y 0x125 = 001 0010 0101: difieren en
    # el noveno bit del identificador (posición 9; el SOF es la 0)
    assert bit == 9


def test_estandar_gana_a_extendida_con_la_misma_base():
    est = TramaCAN(0x123)
    ext = TramaCAN(0x123 << 18, extendida=True)
    ganador, bit = arbitraje([ext, est])
    assert ganador == 1 and bit == 12       # RTR (0) frente a SRR (1)


def test_datos_gana_a_remota():
    ganador, _ = arbitraje([TramaCAN(0x200, rtr=True),
                            TramaCAN(0x200, b"\x00")])
    assert ganador == 1
