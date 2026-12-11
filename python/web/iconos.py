"""Dibuja los iconos de la PWA (web/pwa/iconos/) con Pillow.

Un icono normal de 192 y 512 px y uno «maskable» de 512 px: en este
el dibujo cabe en el círculo central del 80 % del lado, porque el
sistema del móvil puede recortarlo en círculo, gota o cuadrado.

    python -m web.iconos
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DESTINO = Path(__file__).resolve().parents[2] / "web" / "pwa" / "iconos"
FONDO, TINTA = (18, 18, 18), (238, 238, 238)


def icono(lado: int, zona_segura: float = 1.0) -> Image.Image:
    """Cuadrado oscuro con una gráfica y «ESP32» dentro de la zona."""
    im = Image.new("RGB", (lado, lado), FONDO)
    d = ImageDraw.Draw(im)
    m = lado * (1 - zona_segura) / 2 + lado * 0.12   # margen
    ancho = lado - 2 * m
    puntos = [(m + ancho * x, m + ancho * (0.55 - 0.35 * y))
              for x, y in ((0, .2), (.25, .6), (.5, .35), (.75, .9),
                           (1, .5))]
    d.line(puntos, fill=TINTA, width=max(2, lado // 40), joint="curve")
    fuente = ImageFont.load_default(size=int(ancho * 0.22))
    d.text((lado / 2, m + ancho * 0.82), "ESP32", fill=TINTA,
           font=fuente, anchor="mm")
    return im


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    icono(192).save(DESTINO / "icono-192.png", optimize=True)
    icono(512).save(DESTINO / "icono-512.png", optimize=True)
    icono(512, zona_segura=0.8).save(
        DESTINO / "icono-mascara-512.png", optimize=True)
    for f in sorted(DESTINO.glob("*.png")):
        print(f.name, Image.open(f).size)


if __name__ == "__main__":
    main()
