"""Dimensionado de una instalación de series temporales.

Cuántos puntos, cuánto disco y cuánto tráfico para N sensores con
una lectura cada T segundos. Lo usa calculos/cap61.py; los supuestos
van en los argumentos para que se vean.
"""
from __future__ import annotations

from .protocolo_lineas import linea

DIA = 86400


def puntos_dia(sensores: int, periodo_s: float, campos: int) -> float:
    """Valores de campo al día (InfluxDB guarda cada campo aparte)."""
    return sensores * campos * DIA / periodo_s


def bytes_linea(ejemplo: str) -> int:
    return len(ejemplo.encode()) + 1          # + el salto de línea


def trafico_dia(sensores, periodo_s, bytes_por_linea, lote,
                cabeceras_http=350):
    """Bytes al día por HTTP: las líneas más las cabeceras de una
    petición por lote (hipótesis: 350 B de cabeceras, sin TLS)."""
    lineas = sensores * DIA / periodo_s
    return lineas * bytes_por_linea + lineas / lote * cabeceras_http


def disco(sensores, periodo_s, campos, bytes_por_valor, dias):
    """Disco ocupado: valores × bytes por valor ya comprimido.
    bytes_por_valor es una HIPÓTESIS (depende de cuánto cambien los
    datos); el capítulo da un intervalo y pide medirlo."""
    return puntos_dia(sensores, periodo_s, campos) * dias * \
        bytes_por_valor


def ejemplo_61a() -> str:
    """La línea que escribe el 61a, con valores típicos."""
    return linea("ambiente", {"placa": "a1b2c3", "sala": "salon"},
                 {"temp": 21.53, "hum": 48.2, "pres": 1013.2,
                  "rssi": -61}, 1764766800)
