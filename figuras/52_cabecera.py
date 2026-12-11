"""Figura 52-cabecera: los 16 bytes de cabecera de un paquete de Meshtastic.

struct PacketHeader de src/mesh/RadioInterface.h (firmware 2.7.26): destino,
origen e identificador en 32 bits little endian; un byte de banderas
(PACKET_FLAGS_*), el hash del canal, el último byte del siguiente salto y el
del nodo que retransmitió. Detrás va el protobuf Data cifrado con AES-CTR.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from _mensajes import guardar

fig, ax = plt.subplots(figsize=(4.7, 2.2))
ax.set_xlim(0, 20.2)
ax.set_ylim(0, 4.4)
ax.axis("off")
campos = [("to\n(destino)", 4), ("from\n(origen)", 4), ("id", 4), ("flags", 1), ("canal", 1),
          ("sig.", 1), ("retr.", 1), ("Data cifrado\n(AES-CTR)", 3)]
ANCHO = {4: 2.9, 1: 1.85, 3: 3.3}   # ancho dibujado (no a escala)
x = 0.2
for i, (txt, n) in enumerate(campos):
    gris = "0.85" if i == 3 else ("0.65" if i == len(campos) - 1 else "white")
    w = ANCHO[n]
    ax.add_patch(Rectangle((x, 2.6), w, 1.1, fc=gris, ec="black", lw=0.8))
    ax.text(x + w / 2, 3.15, txt, ha="center", va="center", fontsize=7)
    if i < len(campos) - 1:
        ax.text(x + w / 2, 2.4, f"{n} B", ha="center", va="top", fontsize=7, color="0.3")
    if i == 3:
        x_flags = x
    x += w
ax.text(0.2, 4.05, "cabecera en claro: 16 bytes", fontsize=7)
ax.annotate("", xy=(0.2 + 3 * 2.9 + 4 * 1.85, 3.95), xytext=(0.2, 3.95), arrowprops=dict(arrowstyle="<->", lw=0.6))
# el byte de banderas, bit a bit
bits = [("hop_start", 3), ("vía\nMQTT", 1), ("quiere\nACK", 1), ("hop_limit", 3)]
x0 = 2.6
ax.text(x0 - 0.2, 1.3, "flags:", ha="right", va="center", fontsize=7)
xb = x0
for txt, n in bits:
    ax.add_patch(Rectangle((xb, 0.8), 1.85 * n, 1.0, fc="0.85", ec="black", lw=0.8))
    ax.text(xb + 0.925 * n, 1.3, txt, ha="center", va="center", fontsize=7)
    xb += 1.85 * n
ax.text(x0, 0.6, "bit 7", fontsize=7, va="top", color="0.3")
ax.text(xb, 0.6, "bit 0", fontsize=7, va="top", ha="right", color="0.3")
ax.plot([x_flags, x0], [2.6, 1.8], color="0.5", lw=0.5, ls=":")
ax.plot([x_flags + 1.85, xb], [2.6, 1.8], color="0.5", lw=0.5, ls=":")
guardar(fig, "52-cabecera.png")
