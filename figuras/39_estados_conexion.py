"""Figura 39-estados-conexion: máquina de estados del proyecto 39a.

PARADO -> CONECTANDO (WiFi.begin) -> CONECTADO (evento GOT_IP).
Una desconexión o un plazo de 15 s sin IP llevan a ESPERANDO; tras la
espera (500 ms, que se dobla hasta 60 s, ±20 %) se vuelve a intentar.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.9))
ax.set_xlim(0, 12)
ax.set_ylim(0, 7)
ax.axis("off")
cajas = {"PARADO": (1.3, 5.6), "CONECTANDO": (6.0, 5.6),
         "CONECTADO": (10.5, 5.6), "ESPERANDO": (6.0, 1.3)}
for nombre, (x, y) in cajas.items():
    ax.add_patch(FancyBboxPatch((x - 1.2, y - 0.4), 2.4, 0.8,
                                boxstyle="round,pad=0.05",
                                fc="0.88" if nombre == "CONECTADO"
                                else "white", ec="black", lw=0.9))
    ax.text(x, y, nombre, ha="center", va="center", weight="bold")


def flecha(a, b, texto, curva=0.0, dx=0.0, dy=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8,
                                 lw=0.8, color="black",
                                 connectionstyle=f"arc3,rad={curva}"))
    ax.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, texto,
            ha="center", va="center", fontsize=7)


flecha((2.5, 5.6), (4.8, 5.6), "WiFi.begin()", dy=0.3)
flecha((7.2, 5.6), (9.3, 5.6), "evento\nGOT_IP", dy=0.42)
flecha((10.3, 5.2), (7.1, 1.6), "evento DISCONNECTED\n(motivo)", -0.2,
       1.4, -0.9)
flecha((5.6, 5.2), (5.6, 1.7), "15 s sin IP\no DISCONNECTED", 0, -1.25)
flecha((6.4, 1.7), (6.4, 5.2), "vence la espera:\nconectar()", 0, 1.2)
ax.text(6.0, 0.35, "espera = 0,5 s · 2ᵏ (máx. 60 s) ± 20 %; "
        "al conectar, k = 0", ha="center", fontsize=7)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "39-estados-conexion.png"
fig.savefig(salida, dpi=300)
print(salida)
