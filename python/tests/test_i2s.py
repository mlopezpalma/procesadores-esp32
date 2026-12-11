"""Pruebas del decodificador I2S/PCM/TDM y del paso de PDM a PCM
(capítulo 14). Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decodificadores import errores  # noqa: E402
from decodificadores.i2s import (  # noqa: E402
    DecodificadorI2S, amplitud_a, cic_decimar, dbfs, modulador_pdm,
    muestras_de, senal_i2s, senoidal)

FS_AUDIO = 8000


def aleatorias(bits, n, semilla):
    rng = random.Random(semilla)
    return [rng.randrange(-(1 << (bits - 1)), 1 << (bits - 1))
            for _ in range(n)]


def ida_y_vuelta(formato, bits, ancho=None, n=12):
    extremos = [-(1 << (bits - 1)), (1 << (bits - 1)) - 1]
    izq = aleatorias(bits, n, 1) + extremos
    der = aleatorias(bits, n, 2) + [0, -1]
    ancho_r = ancho or bits
    fs = 4 * FS_AUDIO * 2 * ancho_r
    tr = senal_i2s([izq, der], bits, FS_AUDIO, fs, formato=formato,
                   ancho_ranura=ancho)
    ev = DecodificadorI2S(formato, bits, ancho_ranura=ancho)\
        .decodificar(tr)
    return izq, der, ev


@pytest.mark.parametrize("formato", ["philips", "msb", "pcm"])
@pytest.mark.parametrize("bits", [16, 24, 32])
def test_ida_y_vuelta(formato, bits):
    izq, der, ev = ida_y_vuelta(formato, bits)
    assert not errores(ev)
    assert muestras_de(ev, 0) == izq and muestras_de(ev, 1) == der


def test_24_bits_en_ranuras_de_32_como_el_inmp441():
    izq, der, ev = ida_y_vuelta("philips", 24, ancho=32)
    assert muestras_de(ev, 0) == izq and not errores(ev)


def test_tdm_de_cuatro_ranuras():
    canales = [aleatorias(16, 10, s) for s in range(4)]
    fs = 4 * FS_AUDIO * 4 * 16
    tr = senal_i2s(canales, 16, FS_AUDIO, fs, formato="pcm")
    ev = DecodificadorI2S("pcm", 16, ranuras=4).decodificar(tr)
    assert not errores(ev)
    for r in range(4):
        assert muestras_de(ev, r) == canales[r]


def test_formato_equivocado_desplaza_un_bit():
    # se emite Philips y se decodifica como MSB: cada muestra sale
    # desplazada un bit (aproximadamente, el doble con otro bit)
    izq = [1000, -1000, 1234]
    tr = senal_i2s([izq, [0, 0, 0]], 16, FS_AUDIO, 4 * FS_AUDIO * 32)
    ev = DecodificadorI2S("msb", 16).decodificar(tr)
    assert muestras_de(ev, 0) != izq


def test_ranura_con_un_reloj_de_menos():
    izq, der = aleatorias(16, 6, 3), aleatorias(16, 6, 4)
    tr = senal_i2s([izq, der], 16, FS_AUDIO, 4 * FS_AUDIO * 32,
                   relojes_de_menos=2)
    ev = DecodificadorI2S("philips", 16).decodificar(tr)
    err = errores(ev)
    assert err and "15 relojes" in err[0].error


def test_jitter_pequeno_no_molesta():
    izq, der = aleatorias(24, 8, 5), aleatorias(24, 8, 6)
    fs = 8 * FS_AUDIO * 64
    tr = senal_i2s([izq, der], 24, FS_AUDIO, fs, ancho_ranura=32,
                   jitter=0.05 / (FS_AUDIO * 64), semilla=1)
    ev = DecodificadorI2S("philips", 24, ancho_ranura=32)\
        .decodificar(tr)
    assert muestras_de(ev, 0) == izq and muestras_de(ev, 1) == der


# ------------------------------------------------------- PDM a PCM

def test_pdm_a_pcm_recupera_el_seno():
    """Seno de 1 kHz y amplitud 0,5 modulado en PDM a 1,024 MHz
    (64 × 16 kHz) y filtrado con un CIC de orden 4 que diezma por 64.
    La atenuación del CIC a 1 kHz es de un 2,5 %."""
    osr, fs_pcm = 64, 16000
    x = senoidal(1000, fs_pcm * osr, osr * 1600, 0.5)
    pcm = cic_decimar(modulador_pdm(x), osr, 4)
    a = amplitud_a(pcm[100:], 1000, fs_pcm)
    assert 0.47 < a < 0.50
    # y casi nada a otras frecuencias
    assert amplitud_a(pcm[100:], 3000, fs_pcm) < 0.01


def test_densidad_de_unos_sigue_a_la_senal():
    for nivel in (-0.5, 0.0, 0.5):
        bits = modulador_pdm([nivel] * 4000)
        densidad = sum(bits) / len(bits)
        assert densidad == pytest.approx((1 + nivel) / 2, abs=0.01)


def test_dbfs_de_un_seno_a_media_escala():
    x = senoidal(1000, 16000, 1600, 0.5)
    assert dbfs(x) == pytest.approx(-6.02, abs=0.05)
