"""Figura 56-informes-hid (mod.: modificadores; res.: reservado;
t1: primera tecla; bot.: botones; rue.: rueda): los tres informes de entrada de 56a y 56b,
byte a byte, tal como llegan al PC (con el identificador delante).

Formatos: hid.h de TinyUSB (hid_keyboard_report_t,
hid_mouse_report_t, hid_gamepad_report_t) e identificadores de
USBHID.h del núcleo 3.3.13. Los valores de ejemplo los decodifica
usbdisp/hid.py en tests/test_usbdisp.py.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import tiempos

filas = [
    ("teclado (ID 1)\n«H» = Mayús + h",
     [("ID\n01", 1), ("mod.\n02", 1), ("res.\n00", 1),
      ("t1\n0B", 1), ("teclas 2…6\n00 00 00 00 00", 5)]),
    ("ratón (ID 2)\nclic y dx = −10",
     [("ID\n02", 1), ("bot.\n01", 1), ("x\nF6", 1), ("y\n05", 1),
      ("rue.\n00", 1), ("pan\n00", 1)]),
    ("mando (ID 3)\nx = 127, A + START",
     [("ID\n03", 1), ("x\n7F", 1), ("y\n81", 1), ("z, rz, rx, ry\n00 ×4", 4),
      ("hat\n00", 1), ("botones (u32)\n01 08 00 00", 4)]),
]
fig, ax = plt.subplots(figsize=(4.7, 2.6))
ancho = 0.42
for k, (nombre, campos) in enumerate(filas):
    y = 2 - k
    ax.text(-0.1, y + 0.3, nombre, ha="right", va="center", fontsize=7)
    x = 0.0
    for j, (texto, n) in enumerate(campos):
        gris = tiempos.GRIS_CLARO if j == 0 else "1.0"
        ax.add_patch(Rectangle((x, y), n * ancho, 0.6, fc=gris,
                               ec="black", lw=0.6))
        ax.text(x + n * ancho / 2, y + 0.3, texto, ha="center",
                va="center", fontsize=7 if n > 1 else 6.9)
        x += n * ancho
    ax.text(x + 0.05, y + 0.3, f"{sum(n for _, n in campos)} B",
            va="center", fontsize=7)
ax.set_xlim(-1.5, 5.75)
ax.set_ylim(-0.15, 2.75)
ax.axis("off")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/56-informes-hid.png", dpi=300)
