"""Figura 17-pila-usb: host, dispositivo, interfaces y endpoints de una
placa con USB-Serial/JTAG (S3, C3, C6, H2) vista desde el PC.

Todo lo inicia el host: el dispositivo solo contesta. Cada endpoint es
un búfer con número y sentido (IN = hacia el host). El endpoint 0 es
el de control, el único bidireccional y el único obligatorio.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

import tiempos

fig, ax = plt.subplots(figsize=(4.7, 2.9))
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.2)
ax.axis("off")


def caja(x, y, w, h, texto, gris="1.0", tam=7.5, negrita=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.1",
                                fc=gris, ec="black", lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=tam, weight="bold" if negrita else "normal")


# host
caja(0.1, 0.4, 2.9, 5.4, "", gris=tiempos.GRIS_CLARO)
ax.text(1.55, 5.45, "HOST (PC)", ha="center", fontsize=7.5,
        weight="bold")
caja(0.35, 3.9, 2.4, 1.1, "programa\n(pio, esptool, Python)")
caja(0.35, 2.45, 2.4, 1.1, "controlador\ncdc_acm / usbser.sys\nWinUSB (JTAG)", tam=7)
caja(0.35, 0.7, 2.4, 1.3, "controlador del bus:\nenumera y reparte\nel tiempo (SOF 1 ms)", tam=7)
# cable
ax.annotate("", (4.0, 1.35), (2.75, 1.35),
            arrowprops=dict(arrowstyle="<->", lw=1.0))
ax.text(3.37, 1.55, "D+ D−", ha="center", fontsize=7)
ax.text(3.37, 0.95, "12 Mbit/s", ha="center", fontsize=7)
# dispositivo
caja(4.0, 0.4, 5.9, 5.4, "", gris=tiempos.GRIS_CLARO)
ax.text(6.95, 5.45, "DISPOSITIVO (ESP32-S3)", ha="center",
        fontsize=7.5, weight="bold")
caja(4.25, 4.35, 5.4, 0.7, "VID 303A · PID 1001 · configuración 1", tam=7)
caja(4.25, 2.45, 2.6, 1.6, "interfaces 0 y 1:\nCDC-ACM\n(puerto serie)", tam=7)
caja(7.05, 2.45, 2.6, 1.6, "interfaz 2:\nJTAG\n(clase del fabricante)", tam=7)
caja(4.25, 0.65, 5.4, 1.45, "", gris="1.0")
ax.text(6.95, 1.8, "endpoints (búferes con número y sentido)",
        ha="center", fontsize=7)
for k, txt in enumerate(["EP0\ncontrol", "EP IN\nbulk", "EP OUT\nbulk",
                         "EP IN\nint.", "EP JTAG\nbulk"]):
    caja(4.35 + k * 1.06, 0.75, 0.98, 0.85, txt, gris=tiempos.GRIS_CLARO,
         tam=7)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/17-pila-usb.png", dpi=300)
