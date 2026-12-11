"""Figura 56-pila-tinyusb: lo que ve el PC cuando un ESP32-S3 se
presenta con TinyUSB como dispositivo compuesto (HID + CDC + vendor).

Cada clase del núcleo 3.3.13 añade su interfaz y pide endpoints a
TinyUSB (tinyusb_enable_interface en esp32-hal-tinyusb.c). En S2 y S3
hay endpoints del 1 al 6, pero solo 5 IN con FIFO (CFG_TUD_NUM_EPS y
CFG_TUD_NUM_IN_EPS en esp32-hal-tinyusb.h): no caben todas las
clases a la vez.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

import tiempos

fig, ax = plt.subplots(figsize=(4.7, 3.1))
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.6)
ax.axis("off")


def caja(x, y, w, h, texto, gris="1.0", tam=7.2, negrita=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=gris, ec="black", lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=tam, weight="bold" if negrita else "normal")


caja(0.1, 5.45, 9.8, 1.0, "dispositivo: VID 303A · PID 0002 · "
     "configuración 1 · 500 mA\nbcdUSB 2.00 (2.10 con BOS) · EP0 de "
     "control, común a todas las interfaces", gris=tiempos.GRIS_CLARO)
cols = [("HID\nteclado, ratón\ny mando · 0x03", ["EP IN int. 1 ms",
                                                    "EP OUT int.",
                                                    "1 ID por informe"]),
        ("CDC-ACM\n(puerto serie)\nclases 0x02 + 0x0A", ["EP IN int. aviso",
                                                         "EP IN bulk",
                                                         "EP OUT bulk"]),
        ("Vendor\n(56f)\nclase 0xFF", ["EP IN bulk", "EP OUT bulk",
                                       "+ MS OS 2.0"])]
for k, (titulo, eps) in enumerate(cols):
    x = 0.15 + k * 3.3
    caja(x, 3.75, 3.0, 1.45, titulo, tam=7.2, negrita=False)
    for j, ep in enumerate(eps):
        caja(x + 0.15, 2.65 - j * 0.85, 2.7, 0.65, ep,
             gris=tiempos.GRIS_CLARO, tam=7)
    ax.annotate("", (x + 1.5, 2.65 + 0.66), (x + 1.5, 3.75),
                arrowprops=dict(arrowstyle="-", lw=0.7))
ax.text(5.0, 0.2, "interfaz: una función para el sistema operativo\n"
        "endpoint: un búfer con número y sentido",
        ha="center", fontsize=7)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/56-pila-tinyusb.png", dpi=300)
