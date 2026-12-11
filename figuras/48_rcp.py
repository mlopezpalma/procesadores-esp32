"""Figura 48-rcp: reparto de la pila Zigbee entre el anfitrión y el coprocesador de radio.

En el diseño RCP de OpenThread, «el núcleo de la pila vive en el procesador
anfitrión y el dispositivo con la radio solo lleva un controlador mínimo de la
capa MAC», y se hablan con el protocolo Spinel (openthread.io, Co-Processor
Designs). La pasarela 48b lo usa así: ZBOSS en el S3 y ot_rcp en el H2, por
UART a 460 800 baudios. A la derecha, el caso del C6 o el H2 solos.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 3.3))


def pila(x, y0, capas, ancho=2.0, alto=0.42):
    for i, (texto, fondo) in enumerate(capas):
        y = y0 + i * alto
        ax.add_patch(FancyBboxPatch((x, y), ancho, alto - 0.05, boxstyle="square,pad=0",
                                    fc=fondo, ec="black", lw=0.6))
        ax.text(x + ancho / 2, y + (alto - 0.05) / 2, texto, ha="center", va="center", fontsize=7)


ANF = [("MAC 802.15.4 (alta)", "white"), ("NWK: malla y rutas", "white"), ("APS y seguridad", "white"),
       ("ZDO y ZCL", "white"), ("tu programa (Arduino)", "0.85"), ("WiFi, NTP, MQTT…", "0.85")]
pila(0.0, 1.6, ANF)
pila(0.0, 0.6, [("UART1 (GPIO4/5)", "0.7")], alto=0.5)
ax.text(1.0, 4.35, "ESP32-S3 (anfitrión)\nZBOSS «remote»", ha="center", va="bottom", fontsize=7.5, weight="bold")
pila(2.6, 1.6, [("radio O-QPSK 2,4 GHz", "0.7"), ("MAC baja: ACK, CSMA,\nfiltro de tramas", "white")],
     alto=0.6)
pila(2.6, 0.6, [("UART0 (GPIO23/24)", "0.7")], alto=0.5)
ax.text(3.6, 2.9, "ESP32-H2 (RCP)\not_rcp de ESP-IDF", ha="center", va="bottom", fontsize=7.5, weight="bold")
ax.annotate("", xy=(2.6, 0.83), xytext=(2.0, 0.83), arrowprops=dict(arrowstyle="<|-|>", lw=0.9, color="black"))
ax.text(2.3, 0.35, "Spinel\n460 800 baud.", ha="center", va="top", fontsize=7)
pila(5.1, 1.6, [("radio y MAC", "0.7"), ("NWK", "white"), ("APS y seguridad", "white"),
                ("ZDO y ZCL", "white"), ("tu programa", "0.85")], ancho=1.6)
ax.text(5.9, 3.85, "C6 o H2 solo\n(nativo)", ha="center", va="bottom", fontsize=7.5, weight="bold")
ax.set_xlim(-0.1, 6.8)
ax.set_ylim(0.0, 4.9)
ax.set_axis_off()
fig.tight_layout()
salida = Path(__file__).parent / "png" / "48-rcp.png"
fig.savefig(salida, dpi=300)
print(salida)
