"""Figura 49-pila: la pila Thread junto a la de WiFi, capa a capa.

Thread usa IEEE 802.15.4 (PHY y MAC), 6LoWPAN (RFC 4944 y 6282),
IPv6, UDP y encima CoAP, Matter u otra aplicación; MLE configura los
enlaces y el encaminamiento. Fuentes: openthread.io (Thread Primer) y
RFC 6282. En grises, 300 ppp, 4,7 in.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent

capas = [  # (texto Thread, texto WiFi, gris)
    ("Aplicación: CoAP, Matter, tu UDP", "Aplicación: HTTP, MQTT, Matter",
     "0.95"),
    ("UDP (puertos comprimidos)", "TCP / UDP", "0.85"),
    ("IPv6 + MLE (enlaces y rutas)", "IPv4 / IPv6", "0.75"),
    ("6LoWPAN: IPHC, NHC y fragmentos", "(no hace falta)", "0.65"),
    ("MAC 802.15.4: tramas de 127 B,\nAES-CCM, ACK, CSMA-CA",
     "MAC 802.11: tramas grandes\n(sin fragmentar IPv6), WPA2/3", "0.55"),
    ("PHY 802.15.4: O-QPSK, 250 kbit/s,\ncanales 11-26 (5 MHz)",
     "PHY 802.11b/g/n/ax: DSSS\no OFDM, canales de 20 MHz", "0.45"),
]
fig, ax = plt.subplots(figsize=(4.7, 3.3))
n = len(capas)
for i, (t, w, g) in enumerate(capas):
    y = n - 1 - i
    for x, texto in ((0.0, t), (1.05, w)):
        ax.add_patch(plt.Rectangle((x, y + 0.05), 1.0, 0.9,
                                   facecolor=g, edgecolor="black",
                                   lw=0.6))
        color = "white" if float(g) < 0.6 else "black"
        ax.text(x + 0.5, y + 0.5, texto, ha="center", va="center",
                fontsize=7, color=color)
ax.text(0.5, n + 0.15, "Thread", ha="center", fontsize=8,
        fontweight="bold")
ax.text(1.55, n + 0.15, "WiFi (comparación)", ha="center", fontsize=8,
        fontweight="bold")
ax.annotate("", xy=(-0.06, 2.0), xytext=(-0.06, 3.0),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(-0.09, 2.5, "48 B → 6 B", rotation=90, ha="right",
        va="center", fontsize=7)
ax.set_xlim(-0.2, 2.1)
ax.set_ylim(-0.1, n + 0.45)
ax.axis("off")
fig.tight_layout()
fig.savefig(AQUI / "png/49-pila.png", dpi=300)
