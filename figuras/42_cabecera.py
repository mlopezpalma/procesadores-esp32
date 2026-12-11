"""Figura 42-cabecera: un PUBLISH QoS 1 byte a byte y la longitud 321.

El paquete se construye con python/mqtt/paquetes.py, así que los
bytes dibujados son los que enviaría el ESP32.
"""
import sys

import matplotlib.pyplot as plt

import tiempos
from _mensajes import caja, guardar, limpiar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from mqtt import paquetes as pq  # noqa: E402

p = pq.publish("a/b", b"22.5", qos=1, ident=10)
campos = [("0x32", "tipo y\nbanderas", 1.6),
          (f"0x{p[1]:02X}", "longitud\nrestante", 1.6),
          ("00 03", "long.\ntema", 2), ("61 2F 62", "tema\n«a/b»", 3),
          ("00 0A", "id\n10", 2), ("32 32 2E 35", "carga\n«22.5»", 4)]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 2.7),
                             gridspec_kw={"height_ratios": [1, 1]})
x = 0.0
for hexa, nombre, n in campos:
    caja(a1, x, 0.5, n * 0.36, 0.45, hexa, relleno="white")
    a1.text(x + n * 0.18, 0.4, nombre, ha="center", va="top", fontsize=7)
    x += n * 0.36
F = 3.2 * 0.36                       # ancho de la cabecera fija
a1.annotate("", xy=(0.0, 1.15), xytext=(F, 1.15),
            arrowprops=dict(arrowstyle="<->", lw=0.6, color="black"))
a1.text(F / 2, 1.2, "cabecera fija", ha="center", fontsize=7)
a1.annotate("", xy=(F, 1.15), xytext=(x, 1.15),
            arrowprops=dict(arrowstyle="<->", lw=0.6, color="black"))
a1.text((F + x) / 2, 1.2, f"{p[1]} bytes que cuenta la longitud "
        "restante", ha="center", fontsize=7)
a1.set_xlim(-0.05, 5.2)
a1.set_ylim(-0.25, 1.45)
limpiar(a1)
# Bits del primer byte y de la longitud 321 → 0xC1 0x02
bits = [("0011", "PUBLISH"), ("0", "DUP"), ("01", "QoS"),
        ("0", "RETAIN")]
x = 0.0
for b, nombre in bits:
    w = max(0.22 * len(b), 0.5)
    caja(a2, x, 0.55, w, 0.4, b, relleno="white")
    a2.text(x + w / 2, 0.45, nombre, ha="center", va="top", fontsize=7)
    x += w
a2.text(0.0, 1.15, "byte 0x32", fontsize=7, weight="bold")
x0 = 2.65
for i, (b, txt) in enumerate((("1 1000001", "sigue | 65"),
                              ("0 0000010", "fin | 2 × 128"))):
    caja(a2, x0 + i * 1.2, 0.55, 1.1, 0.4, b, relleno="white")
    a2.text(x0 + i * 1.2 + 0.55, 0.45, txt, ha="center", va="top",
            fontsize=7)
a2.text(x0, 1.15, "longitud 321 = 65 + 2 × 128 → 0xC1 0x02", fontsize=7,
        weight="bold")
a2.set_xlim(-0.05, 5.2)
a2.set_ylim(-0.05, 1.35)
limpiar(a2)
fig.tight_layout()
guardar(fig, "42-cabecera.png")
