"""Ancho de banda y fotogramas por segundo de los buses de pantalla (capítulos 36 y 37).

Modelos ideales (cota superior): no cuentan las órdenes de ventana, los huecos entre
transferencias DMA ni el tiempo de dibujar. Las medidas en placa saldrán por debajo.
"""
from __future__ import annotations


def fps_spi(ancho: int, alto: int, f_sck_hz: float, bits_px: int = 16) -> float:
    """SPI de un hilo de datos: un bit por flanco de reloj."""
    return f_sck_hz / (ancho * alto * bits_px)


def fps_i80(ancho: int, alto: int, f_wr_hz: float, bits_bus: int = 8, bits_px: int = 16) -> float:
    """Paralelo 8080 (i80): bits_bus bits en cada pulso de WR."""
    return f_wr_hz * bits_bus / (ancho * alto * bits_px)


def fps_rgb(ancho: int, alto: int, pclk_hz: float, hpw: int, hbp: int, hfp: int,
            vpw: int, vbp: int, vfp: int) -> float:
    """RGB paralelo: la pantalla no tiene memoria y se barre entera, con sus márgenes (porches), sin parar."""
    return pclk_hz / ((ancho + hpw + hbp + hfp) * (alto + vpw + vbp + vfp))


def caudal_rgb_bytes(pclk_hz: float, bits_px: int = 16) -> float:
    """Bytes por segundo que el DMA saca del búfer de fotograma (en PSRAM) mientras el panel está encendido."""
    return pclk_hz * bits_px / 8


def tiempo_envio_s(pixeles: int, f_bits_s: float, bits_px: int = 16) -> float:
    """Tiempo de mandar un trozo de pixeles por un bus de f_bits_s bits por segundo."""
    return pixeles * bits_px / f_bits_s
