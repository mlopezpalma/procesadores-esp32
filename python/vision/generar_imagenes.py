"""Genera las imágenes de prueba del capítulo 67 en imagenes/.

Todas salen de código con semillas fijas, así que se pueden rehacer:
    python vision/generar_imagenes.py
Grises en PGM (P5) y una de color en PPM (P6). La de texto usa la
fuente por defecto de Pillow; las de QR, segno.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

try:
    from . import pgm
except ImportError:                       # ejecutado como script
    import pgm  # type: ignore[no-redef]

CARPETA = Path(__file__).resolve().parent / "imagenes"
URL_QR = "https://github.com/mlopezpalma/procesadores-esp32"


def formas(ancho=160, alto=120, fondo=40) -> np.ndarray:
    """Rectángulo, círculo, triángulo y dos puntos sobre fondo oscuro."""
    im = Image.new("L", (ancho, alto), fondo)
    d = ImageDraw.Draw(im)
    d.rectangle([12, 14, 52, 48], fill=200)
    d.ellipse([80, 10, 120, 50], fill=150)
    d.polygon([(30, 105), (60, 65), (90, 105)], fill=230)
    d.rectangle([130, 90, 131, 91], fill=255)       # punto de 2 x 2
    d.rectangle([140, 70, 150, 110], fill=180)
    return np.array(im)


def con_ruido(img: np.ndarray, sigma: float, semilla: int) -> np.ndarray:
    rng = np.random.default_rng(semilla)
    r = img.astype(np.float64) + rng.normal(0, sigma, img.shape)
    return np.clip(np.rint(r), 0, 255).astype(np.uint8)


def texto(ancho=160, alto=120) -> np.ndarray:
    im = Image.new("L", (ancho, alto), 235)
    d = ImageDraw.Draw(im)
    for i, linea in enumerate(("ESP32 VISION", "Otsu y Sobel", "0123456789")):
        d.text((10, 15 + 32 * i), linea, fill=20)
    return np.array(im)


def bimodal(ancho=160, alto=120) -> np.ndarray:
    """Pieza clara (170) sobre cinta oscura (70), con ruido gaussiano."""
    img = np.full((alto, ancho), 70, np.uint8)
    yy, xx = np.mgrid[:alto, :ancho]
    img[(xx - 80) ** 2 / 45 ** 2 + (yy - 60) ** 2 / 30 ** 2 <= 1] = 170
    return con_ruido(img, 18, 7)


def escena_linea(forma: str, ancho=160, alto=120) -> np.ndarray:
    """Suelo claro (190) con una línea negra (30) de 8 píxeles."""
    im = Image.new("L", (ancho, alto), 190)
    d = ImageDraw.Draw(im)
    if forma == "recta":
        d.line([(100, alto), (100, 0)], fill=30, width=8)
    elif forma == "curva":
        pts = [(int(60 + 0.006 * (alto - y) ** 2), y) for y in range(alto, -1, -4)]
        d.line(pts, fill=30, width=8)
    return con_ruido(np.array(im), 6, 3)


def movimiento(paso: int) -> np.ndarray:
    """Misma escena con un objeto que avanza 12 píxeles por fotograma."""
    im = Image.new("L", (160, 120), 120)
    d = ImageDraw.Draw(im)
    d.rectangle([5, 80, 60, 115], fill=90)          # mueble que no se mueve
    x = 30 + 12 * paso
    d.ellipse([x, 30, x + 24, 54], fill=220)
    return con_ruido(np.array(im), 4, 10 + paso)


def color() -> np.ndarray:
    """Pelota roja, cuadrado azul y fondo gris verdoso (RGB 8 bits)."""
    im = Image.new("RGB", (160, 120), (110, 120, 105))
    d = ImageDraw.Draw(im)
    d.ellipse([95, 30, 135, 70], fill=(210, 40, 35))
    d.rectangle([20, 60, 55, 95], fill=(40, 60, 200))
    d.ellipse([10, 10, 16, 16], fill=(200, 60, 50))  # mancha roja pequeña
    return con_ruido(np.array(im), 5, 11)


def qr(texto_qr: str, angulo: float = 0.0, ancho=320, alto=240) -> np.ndarray:
    import segno
    codigo = segno.make(texto_qr, error="m")
    matriz = np.array([[0 if m else 255 for m in fila]
                       for fila in codigo.matrix], np.uint8)
    modulo = 4                                       # píxeles por módulo
    q = np.kron(matriz, np.ones((modulo, modulo), np.uint8))
    q = np.pad(q, 4 * modulo, constant_values=255)   # zona de silencio
    im = Image.new("L", (ancho, alto), 150)
    pieza = Image.fromarray(q).rotate(angulo, expand=True, fillcolor=150)
    im.paste(pieza, ((ancho - pieza.width) // 2, (alto - pieza.height) // 2))
    return con_ruido(np.array(im), 5, 5)


def todas() -> dict[str, np.ndarray]:
    return {
        "formas.pgm": formas(),
        "ruido.pgm": con_ruido(formas(), 20, 1),
        "texto.pgm": texto(),
        "bimodal.pgm": bimodal(),
        "uniforme.pgm": np.full((120, 160), 128, np.uint8),
        "gradiente.pgm": np.tile(np.linspace(0, 255, 160).astype(np.uint8),
                                 (120, 1)),
        "linea_recta.pgm": escena_linea("recta"),
        "linea_curva.pgm": escena_linea("curva"),
        "linea_ninguna.pgm": escena_linea("ninguna"),
        "movimiento_a.pgm": movimiento(0),
        "movimiento_b.pgm": movimiento(1),
        "qr.pgm": qr(URL_QR),
        "qr_girado.pgm": qr(URL_QR, 20),
        "color.ppm": color(),
    }


def main() -> None:
    CARPETA.mkdir(exist_ok=True)
    for nombre, img in todas().items():
        pgm.escribir(CARPETA / nombre, img)
        print(CARPETA.name + "/" + nombre, img.shape)


if __name__ == "__main__":
    main()
