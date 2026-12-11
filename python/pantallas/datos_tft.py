"""Genera los archivos de data/ de los proyectos 35c y 35d.

  35c: prueba.jpg (240 x 160, carta de ajuste con degradados) y
       icono.png (96 x 96 con transparencia);
  35d: Sans24.vlw y Sans48.vlw (fuentes suavizadas con tildes y ñ,
       hechas desde DejaVu Sans, licencia libre de Bitstream Vera).

Uso:  python -m pantallas.datos_tft     (desde repo/python)
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

from . import vlw

PROYECTOS = Path(__file__).resolve().parents[2] / "proyectos"
TTF = str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf")


def carta(ancho: int = 240, alto: int = 160) -> Image.Image:
    im = Image.new("RGB", (ancho, alto))
    px = im.load()
    for x in range(ancho):
        v = x * 255 // (ancho - 1)
        for y in range(alto):
            banda = y * 4 // alto           # rojo, verde, azul, gris
            px[x, y] = [(v, 0, 0), (0, v, 0), (0, 0, v), (v, v, v)][banda]
    d = ImageDraw.Draw(im)
    d.text((8, 4), "JPEG 240x160", fill=(255, 255, 255),
           font=ImageFont.truetype(TTF, 14))
    return im


def icono(lado: int = 96) -> Image.Image:
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))   # fondo transparente
    d = ImageDraw.Draw(im)
    d.ellipse((4, 4, lado - 5, lado - 5), fill=(255, 200, 0, 255),
              outline=(0, 0, 0, 255), width=3)
    d.ellipse((28, 30, 38, 44), fill=(0, 0, 0, 255))
    d.ellipse((58, 30, 68, 44), fill=(0, 0, 0, 255))
    d.arc((24, 36, 72, 76), 20, 160, fill=(0, 0, 0, 255), width=4)
    return im


def main() -> int:
    d35c = PROYECTOS / "35c-tft-imagenes" / "data"
    d35d = PROYECTOS / "35d-tft-medidor-dos-nucleos" / "data"
    d35c.mkdir(parents=True, exist_ok=True)
    d35d.mkdir(parents=True, exist_ok=True)
    carta().save(d35c / "prueba.jpg", quality=85)
    icono().save(d35c / "icono.png", optimize=True)
    for t in (24, 48):
        (d35d / f"Sans{t}.vlw").write_bytes(vlw.generar(TTF, t))
    for f in sorted(list(d35c.iterdir()) + list(d35d.iterdir())):
        print(f"{f.relative_to(PROYECTOS)}: {f.stat().st_size} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
