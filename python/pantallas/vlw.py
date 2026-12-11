"""Fuentes suavizadas .vlw a partir de un TTF, con tildes y ñ.

El formato es el que lee VLWfont::loadFont de LovyanGFX 1.3.1
(lgfx_fonts.cpp): todo en enteros de 32 bits big endian.

  cabecera (6):  n.º de glifos, versión, tamaño, 0, ascenso, descenso
  por glifo (7): código Unicode, alto, ancho, avance x, dY, dX, 0
  mapas:         alto x ancho bytes por glifo, alfa de 0 a 255

dY es la altura del glifo sobre la línea base y dX el margen
izquierdo. LovyanGFX busca los glifos con std::lower_bound, así que
deben ir ordenados por código.

Uso:  python -m pantallas.vlw DejaVuSans.ttf 24 Sans24.vlw
"""
from __future__ import annotations

import argparse
import struct
import sys

# ASCII imprimible más lo que necesita el castellano y el símbolo de grado
CARACTERES = ("".join(chr(c) for c in range(0x20, 0x7F))
              + "¡¿áéíóúüñÁÉÍÓÚÜÑ°ºª€")


def generar(ttf: str, tamano: int, caracteres: str = CARACTERES) -> bytes:
    """Rasteriza cada carácter con suavizado y escribe el .vlw."""
    from PIL import ImageFont
    fuente = ImageFont.truetype(ttf, tamano)
    ascenso, descenso = fuente.getmetrics()
    glifos = []
    for c in sorted(set(caracteres)):
        mascara = fuente.getmask(c, mode="L")
        ancho, alto = mascara.size
        izq, arriba, _, _ = fuente.getbbox(c)
        avance = round(fuente.getlength(c))
        mapa = bytes(mascara.getpixel((x, y)) for y in range(alto)
                     for x in range(ancho))
        glifos.append((ord(c), alto, ancho, avance, ascenso - arriba, izq, mapa))
    out = bytearray(struct.pack(">6i", len(glifos), 11, tamano, 0,
                                ascenso, -descenso))
    for g in glifos:
        out += struct.pack(">7i", *g[:6], 0)
    for g in glifos:
        out += g[6]
    return bytes(out)


def leer(datos: bytes) -> dict:
    """Lee un .vlw como lo hace LovyanGFX (para las pruebas)."""
    n, version, tamano, _, asc, desc = struct.unpack_from(">6i", datos, 0)
    glifos, ptr = {}, 24 + 28 * n
    for i in range(n):
        cod, alto, ancho, avance, dy, dx, _ = struct.unpack_from(
            ">7i", datos, 24 + 28 * i)
        glifos[cod] = {"alto": alto, "ancho": ancho, "avance": avance,
                       "dy": dy, "dx": dx,
                       "mapa": datos[ptr:ptr + alto * ancho]}
        ptr += alto * ancho
    return {"n": n, "version": version, "tamano": tamano,
            "ascenso": abs(asc), "descenso": abs(desc), "glifos": glifos,
            "codigos": [struct.unpack_from(">i", datos, 24 + 28 * i)[0]
                        for i in range(n)], "fin": ptr}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pantallas.vlw")
    p.add_argument("ttf")
    p.add_argument("tamano", type=int)
    p.add_argument("salida")
    a = p.parse_args(argv)
    datos = generar(a.ttf, a.tamano)
    with open(a.salida, "wb") as f:
        f.write(datos)
    print(f"{a.salida}: {leer(datos)['n']} glifos, {len(datos)} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
