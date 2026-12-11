"""Figura 49-trama: cuánto queda para los datos en una trama 802.15.4.

Fila 1, sin comprimir (RFC 4944 §1): 127 B de PSDU, 25 B de cabecera
MAC máxima, 21 B de seguridad AES-CCM-128, 40 B de IPv6, 8 B de UDP
y 33 B de datos. Fila 2, con IPHC + NHC (vector «UDP fully
compressed» de OpenThread, 6 B): 75 B de datos. Los números salen de
calculos/cap49.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent
c = json.loads(subprocess.run(
    [sys.executable, "-I", str(AQUI.parent / "calculos/cap49.py")],
    capture_output=True, text=True, check=True).stdout)


def n(clave):
    return int(c[clave].split()[0])


filas = [
    ("Sin comprimir", [("MAC", 25, "0.35"), ("seguridad", 21, "0.55"),
                       ("IPv6", 40, "0.75"), ("UDP", 8, "0.85"),
                       ("datos", n("tras_udp"), "white")]),
    ("Con IPHC + NHC", [("MAC", 25, "0.35"), ("seguridad", 21, "0.55"),
                        ("", n("udp_con"), "0.80"),
                        ("datos", n("app_con_iphc"), "white")]),
]
fig, ax = plt.subplots(figsize=(4.7, 1.7))
for i, (nombre, partes) in enumerate(filas):
    y = 1 - i
    x = 0
    for texto, b, g in partes:
        ax.add_patch(plt.Rectangle((x, y), b, 0.6, facecolor=g,
                                   edgecolor="black", lw=0.6))
        color = "white" if g in ("0.35", "0.55") else "black"
        etiqueta = f"{texto}\n{b} B" if texto else f"{b} B"
        ax.text(x + b / 2, y + 0.3, etiqueta, ha="center", va="center",
                fontsize=7, color=color)
        x += b
    ax.text(-2, y + 0.3, nombre, ha="right", va="center", fontsize=7)
ax.annotate("", xy=(0, -0.15), xytext=(127, -0.15),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(63.5, -0.32, "127 B: tamaño máximo de la trama (aMaxPHYPacketSize)",
        ha="center", va="top", fontsize=7)
ax.set_xlim(-30, 128)
ax.set_ylim(-0.6, 1.7)
ax.axis("off")
fig.tight_layout()
fig.savefig(AQUI / "png/49-trama.png", dpi=300)
