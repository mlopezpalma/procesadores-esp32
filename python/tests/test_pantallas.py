"""Pruebas de las herramientas de pantallas (capítulos 34 y 35).

RGB565 (casos límite y error de cuantificación), memoria por páginas
de la OLED (ida y vuelta, bit de cada píxel, columnas del SH1106) y
fuente .vlw (cabecera, orden de glifos, tildes y tamaño del archivo).
Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import random
import struct
import sys
from pathlib import Path

import matplotlib
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pantallas import oled, rgb565, vlw  # noqa: E402

TTF = str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf")


# ---------------------------------------------------------------- RGB565
@pytest.mark.parametrize("color, palabra", [
    ((0, 0, 0), 0x0000), ((255, 255, 255), 0xFFFF), ((255, 0, 0), 0xF800),
    ((0, 255, 0), 0x07E0), ((0, 0, 255), 0x001F)])
def test_colores_basicos(color, palabra):
    assert rgb565.a565(*color) == palabra
    assert rgb565.de565(palabra) == color          # los extremos vuelven exactos


def test_error_de_cuantificacion():
    # 5 bits: pasos de 8 niveles; 6 bits: pasos de 4 -> error < paso
    r, g, b = rgb565.error_maximo()
    assert r <= 7 and b <= 7 and g <= 3 and g < r


def test_bytes_spi_byte_alto_primero():
    assert rgb565.bytes_spi(0xF800) == b"\xf8\x00"


def test_cabecera_c():
    from PIL import Image
    im = Image.new("RGB", (3, 2), (255, 0, 0))
    texto = rgb565.cabecera_c(im, "rojo")
    assert "rojo[6]" in texto and texto.count("0xF800") == 6


# ------------------------------------------------------------------ OLED
def test_paginas_ida_y_vuelta():
    rng = random.Random(1)
    px = [[rng.randint(0, 1) for _ in range(128)] for _ in range(64)]
    mem = oled.a_paginas(px)
    assert len(mem) == 1024                       # 128 x 64 / 8
    assert oled.de_paginas(mem) == px


def test_bit_de_cada_pixel():
    px = [[0] * 128 for _ in range(64)]
    px[0][0] = px[9][5] = px[63][127] = 1
    mem = oled.a_paginas(px)
    assert mem[0] == 0x01                         # fila 0: bit 0 de la página 0
    assert oled.posicion(5, 9) == (128 + 5, 1)
    assert mem[128 + 5] == 0x02
    assert mem[1023] == 0x80                      # última fila: bit 7
    assert sum(bin(b).count("1") for b in mem) == 3


def test_columnas_sh1106():
    assert oled.columna_sh1106(0) == (0x02, 0x10)
    assert oled.columna_sh1106(127) == (0x01, 0x18)   # columna 129 = 0x81


def test_bytes_bus_i2c():
    assert oled.bytes_bus_i2c(1024, 1024) == 1026
    assert oled.bytes_bus_i2c(1024, 32) == 1024 + 2 * 32


# ------------------------------------------------------------------- VLW
@pytest.fixture(scope="module")
def fuente():
    return vlw.generar(TTF, 20)


def test_cabecera_vlw(fuente):
    f = vlw.leer(fuente)
    assert f["n"] == len(set(vlw.CARACTERES))
    assert f["tamano"] == 20 and f["version"] == 11
    assert f["fin"] == len(fuente)                # nada sobra ni falta
    assert struct.unpack(">i", fuente[:4])[0] == f["n"]   # big endian


def test_glifos_ordenados(fuente):
    cods = vlw.leer(fuente)["codigos"]
    assert cods == sorted(cods)                   # lower_bound de LovyanGFX


def test_tildes_y_enye(fuente):
    g = vlw.leer(fuente)["glifos"]
    for c in "áéíóúñÑ¿¡°":
        assert ord(c) in g and max(g[ord(c)]["mapa"]) > 200
    # la tilde sube por encima de la n: la á es más alta que la a
    assert g[ord("á")]["dy"] > g[ord("a")]["dy"]
    assert g[ord("ñ")]["alto"] > g[ord("n")]["alto"]


def test_suavizado(fuente):
    mapa = vlw.leer(fuente)["glifos"][ord("O")]["mapa"]
    grises = sum(1 for v in mapa if 0 < v < 255)
    assert grises > 0                             # hay bordes intermedios
