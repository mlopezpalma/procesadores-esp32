"""RGB565: 16 bits por píxel, 5 de rojo, 6 de verde y 5 de azul.

    bit  15 ... 11 | 10 ... 5 | 4 ... 0
          R4 .. R0 | G5 .. G0 | B4 .. B0

El verde tiene un bit más porque el ojo distingue mejor sus matices.
Por SPI se envía primero el byte alto (big endian).

Uso:  python -m pantallas.rgb565 foto.png imagen.h --ancho 120
"""
from __future__ import annotations

import argparse
import sys


def a565(r: int, g: int, b: int) -> int:
    """Color de 24 bits -> palabra RGB565 (truncando los bits bajos)."""
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def de565(c: int) -> tuple[int, int, int]:
    """Palabra RGB565 -> color de 24 bits.

    Se repiten los bits altos en los bajos para que 0x1F dé 255 y no
    248: así el blanco sigue siendo blanco.
    """
    r5, g6, b5 = (c >> 11) & 0x1F, (c >> 5) & 0x3F, c & 0x1F
    return (r5 << 3) | (r5 >> 2), (g6 << 2) | (g6 >> 4), (b5 << 3) | (b5 >> 2)


def bytes_spi(c: int) -> bytes:
    """Los dos bytes de un píxel en el orden en que salen por SPI."""
    return bytes([c >> 8, c & 0xFF])


def error_maximo() -> tuple[int, int, int]:
    """Mayor error por canal al pasar de 24 bits a RGB565 y volver."""
    peor = [0, 0, 0]
    for v in range(256):
        r, g, b = de565(a565(v, v, v))
        peor = [max(peor[0], abs(r - v)), max(peor[1], abs(g - v)),
                max(peor[2], abs(b - v))]
    return tuple(peor)


def cabecera_c(imagen, nombre: str) -> str:
    """Imagen de Pillow -> cabecera C con un arreglo uint16_t RGB565.

    Las palabras van en el orden de la memoria del ESP32 (little
    endian); LovyanGFX las intercambia al enviarlas.
    """
    im = imagen.convert("RGB")
    w, h = im.size
    px = [a565(*im.getpixel((x, y))) for y in range(h) for x in range(w)]
    filas = [", ".join(f"0x{p:04X}" for p in px[i:i + 8])
             for i in range(0, len(px), 8)]
    return (f"// {nombre}: {w} x {h} píxeles RGB565 ({2 * w * h} bytes)\n"
            "#pragma once\n#include <stdint.h>\n"
            f"constexpr int {nombre}_ancho = {w}, {nombre}_alto = {h};\n"
            f"const uint16_t {nombre}[{w * h}] = {{\n  "
            + ",\n  ".join(filas) + "\n};\n")


def main(argv: list[str] | None = None) -> int:
    from PIL import Image
    p = argparse.ArgumentParser(prog="pantallas.rgb565")
    p.add_argument("imagen")
    p.add_argument("salida")
    p.add_argument("--ancho", type=int, help="escala a este ancho")
    p.add_argument("--nombre", default="imagen")
    a = p.parse_args(argv)
    im = Image.open(a.imagen)
    if a.ancho:
        im = im.resize((a.ancho, round(im.height * a.ancho / im.width)))
    with open(a.salida, "w", encoding="utf-8") as f:
        f.write(cabecera_c(im, a.nombre))
    print(f"{a.salida}: {im.width} x {im.height}, {2 * im.width * im.height} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
