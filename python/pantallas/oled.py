"""Memoria de una OLED SSD1306/SH1106, organizada por páginas.

La GDDRAM del SSD1306 tiene 128 x 64 bits repartidos en 8 páginas de
8 filas (hoja de datos SSD1306 Rev 1.1, apartado 8.7). Cada byte es
una columna de 8 píxeles de una página; el bit 0 es la fila de
arriba. El SH1106 tiene 132 columnas y un panel de 128 se monta
centrado: la columna 0 del panel es la 2 de la memoria.

    byte n de la página p  ->  columna n, filas 8p (bit 0) a 8p+7 (bit 7)
"""
from __future__ import annotations

ANCHO, ALTO = 128, 64
PAGINAS = ALTO // 8


def a_paginas(pixeles: list[list[int]], ancho: int = ANCHO,
              alto: int = ALTO) -> bytes:
    """Matriz [fila][columna] de 0/1 -> bytes de la GDDRAM, página a página."""
    out = bytearray()
    for p in range(alto // 8):
        for x in range(ancho):
            b = 0
            for k in range(8):
                if pixeles[8 * p + k][x]:
                    b |= 1 << k
            out.append(b)
    return bytes(out)


def de_paginas(memoria: bytes, ancho: int = ANCHO,
               alto: int = ALTO) -> list[list[int]]:
    """Bytes de la GDDRAM -> matriz [fila][columna]."""
    px = [[0] * ancho for _ in range(alto)]
    for i, b in enumerate(memoria):
        p, x = divmod(i, ancho)
        for k in range(8):
            px[8 * p + k][x] = (b >> k) & 1
    return px


def posicion(x: int, y: int, ancho: int = ANCHO) -> tuple[int, int]:
    """Píxel (x, y) -> (índice del byte, bit) en la memoria."""
    return (y // 8) * ancho + x, y % 8


def columna_sh1106(x: int, desplazamiento: int = 2) -> tuple[int, int]:
    """Órdenes de columna del SH1106 (parte baja 0x0_, parte alta 0x1_)."""
    c = x + desplazamiento
    return 0x00 | (c & 0x0F), 0x10 | (c >> 4)


def bytes_bus_i2c(datos: int, bloque: int) -> int:
    """Bytes en el bus I2C para enviar `datos` bytes de imagen en
    transacciones de `bloque` bytes: dirección + byte de control + datos."""
    trans = -(-datos // bloque)
    return datos + 2 * trans
