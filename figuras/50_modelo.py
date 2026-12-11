"""Figura 50-modelo: el modelo de datos de Matter con el nodo 50b.

Nodo -> endpoints -> clusters -> atributos y comandos. Endpoint 0:
Root Node (0x0016); endpoint 1: Dimmable Light (0x0101); endpoint 2:
luz de color (la clase MatterColorLight crea Extended Color Light,
0x010D). Identificadores de los clusters y de los tipos de
dispositivo: cabeceras de connectedhomeip (zzz_generated/app-common/
clusters/*/ClusterId.h) y esp_matter_endpoint.h del núcleo 3.3.13.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent
filas = [
    (0, "Nodo 50b (un ID de nodo por fabric)"),
    (1, "Endpoint 0 · Root Node 0x0016"),
    (2, "Descriptor 0x001D · Basic Information 0x0028"),
    (2, "Access Control 0x001F · Operational Credentials 0x003E"),
    (2, "General 0x0030 y Network Commissioning 0x0031"),
    (1, "Endpoint 1 · Dimmable Light 0x0101"),
    (2, "Identify 0x0003 · Groups 0x0004"),
    (2, "On/Off 0x0006: atributo OnOff 0x0000;"),
    (3, "comandos Off 0x00, On 0x01, Toggle 0x02"),
    (2, "Level Control 0x0008: atributo CurrentLevel 0x0000;"),
    (3, "comando MoveToLevelWithOnOff 0x04"),
    (1, "Endpoint 2 · Extended Color Light 0x010D"),
    (2, "On/Off 0x0006 · Level Control 0x0008"),
    (2, "Color Control 0x0300 (tono, saturación, XY)"),
]
fig, ax = plt.subplots(figsize=(4.7, 3.4))
n = len(filas)
for i, (nivel, texto) in enumerate(filas):
    y = n - i
    x = 0.02 + 0.06 * min(nivel, 2) + (0.03 if nivel == 3 else 0)
    gris = ("0.1", "0.45", "0.8", "1.0")[nivel]
    if nivel < 3:
        ax.add_patch(plt.Rectangle((x, y - 0.38), 0.02, 0.76,
                                   color=gris))
    ax.text(x + 0.035, y, texto, va="center", fontsize=7,
            fontweight="bold" if nivel < 2 else "normal")
    if nivel in (1, 2):
        ax.plot([x - 0.05, x - 0.05, x], [y + 0.5, y, y], color="0.4",
                lw=0.5)
ax.set_xlim(0, 1)
ax.set_ylim(0.3, n + 0.7)
ax.axis("off")
fig.tight_layout()
fig.savefig(AQUI / "png/50-modelo.png", dpi=300)
