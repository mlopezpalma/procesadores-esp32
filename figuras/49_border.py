"""Figura 49-border: cómo llega un PC a un nodo Thread.

El border router (OTBR en Linux con un RCP, la placa ESP Thread BR
S3 + H2 o el de Home Assistant) anuncia en la LAN una ruta al
prefijo OMR de la malla (Router Advertisement), publica en mDNS los
servicios que los nodos registran por SRP y, desde Thread 1.4, puede
dar salida a Internet por NAT64 o DHCPv6-PD. Fuentes: openthread.io
(Border Router), Thread 1.3.0 y 1.4 Features White Papers.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

AQUI = Path(__file__).resolve().parent


def caja(ax, x, y, w, h, texto, gris="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.01,rounding_size=0.03",
                                facecolor=gris, edgecolor="black", lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=7)


def flecha(ax, a, b, texto, dy=0.03):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<->",
                                                     lw=0.7))
    ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy, texto,
            ha="center", va="bottom", fontsize=7)


fig, ax = plt.subplots(figsize=(4.7, 2.6))
caja(ax, 0.00, 0.55, 0.22, 0.30, "PC\nPython / aiocoap\nchip-tool")
caja(ax, 0.00, 0.10, 0.22, 0.25, "Router WiFi\ndoméstico")
caja(ax, 0.36, 0.30, 0.28, 0.45,
     "Border router\nhost: Linux (OTBR)\no ESP32-S3\n+ RCP 802.15.4\n(ESP32-H2/C6)",
     "0.85")
caja(ax, 0.78, 0.62, 0.22, 0.22, "Nodo 49d\nfd…:OMR", "0.92")
caja(ax, 0.78, 0.30, 0.22, 0.22, "Nodo 49c\n(router)", "0.92")
caja(ax, 0.78, 0.00, 0.22, 0.20, "Nodo 49f\n(SED)", "0.92")
flecha(ax, (0.22, 0.70), (0.36, 0.62), "IPv6\nruta (RA)")
flecha(ax, (0.22, 0.22), (0.36, 0.40), "WiFi /\nEthernet", dy=-0.12)
flecha(ax, (0.64, 0.60), (0.78, 0.73), "802.15.4")
flecha(ax, (0.64, 0.45), (0.78, 0.41), "")
ax.plot([0.89, 0.89], [0.30, 0.20], color="black", lw=0.7, ls=":")
ax.text(0.36, 0.20, "SRP → mDNS · NAT64 · prefijo OMR", fontsize=7,
        va="top")
ax.set_xlim(-0.02, 1.02)
ax.set_ylim(-0.02, 0.92)
ax.axis("off")
fig.tight_layout()
fig.savefig(AQUI / "png/49-border.png", dpi=300)
