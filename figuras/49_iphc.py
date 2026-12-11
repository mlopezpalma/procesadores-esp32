"""Figura 49-iphc: los bits de una cabecera LOWPAN_IPHC real.

Primeros 2 B del vector «UDP fully compressed» de OpenThread
(tests/unit/test_lowpan.cpp): 0x7E 0x33, seguidos del NHC de UDP
0xF3, los puertos 0x0F y la suma 0xFA 0xCE. Campos según RFC 6282
§3.1.1 y §4.3.3. El significado de cada campo lo da el decodificador
python/thread/sixlowpan.py.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent
bits = f"{0x7E:08b}{0x33:08b}"
campos = [  # (nombre, n.º de bits, significado)
    ("011", 3, "despacho LOWPAN_IPHC"),
    ("TF", 2, "TC y flujo omitidos"),
    ("NH", 1, "UDP comprimido con NHC"),
    ("HLIM", 2, "límite de saltos = 64"),
    ("CID", 1, "contexto 0 implícito"),
    ("SAC", 1, "origen sin contexto (fe80::/64)"),
    ("SAM", 2, "IID de origen = MAC de origen"),
    ("M", 1, "destino unicast"),
    ("DAC", 1, "destino sin contexto (fe80::/64)"),
    ("DAM", 2, "IID de destino = MAC de destino"),
]
fig, ax = plt.subplots(figsize=(4.7, 2.8))
x = 0
for i, (nombre, nb, sig) in enumerate(campos):
    gris = "0.85" if i % 2 else "0.65"
    ax.add_patch(plt.Rectangle((x, 1), nb, 0.7, facecolor=gris,
                               edgecolor="black", lw=0.6))
    for k in range(nb):
        ax.text(x + k + 0.5, 1.35, bits[x + k], ha="center",
                va="center", fontsize=8, family="monospace")
    ax.text(x + nb / 2, 1.85, nombre, ha="center", fontsize=7)
    fila, col = i % 5, i // 5
    ax.text(col * 8.6, 0.75 - fila * 0.28,
            (f"{nombre} = {bits[x:x + nb]}: {sig}" if i
             else f"{bits[x:x + nb]}: {sig}"), fontsize=7,
            va="top")
    x += nb
ax.text(4, 2.25, "0x7E", ha="center", fontsize=8, fontweight="bold")
ax.text(12, 2.25, "0x33", ha="center", fontsize=8, fontweight="bold")
ax.plot([8, 8], [0.95, 2.35], color="black", lw=1.2, ls="--")
ax.text(0, -0.75, "Siguen F3 (NHC de UDP: suma en línea y puertos "
        "0xF0Bx), 0F (puertos 61616\ny 61631) y FA CE (suma): 6 B en "
        "lugar de los 48 B de IPv6 + UDP.", fontsize=7, va="top")
ax.set_xlim(-0.2, 16.2)
ax.set_ylim(-1.35, 2.5)
ax.axis("off")
fig.tight_layout()
fig.savefig(AQUI / "png/49-iphc.png", dpi=300)
