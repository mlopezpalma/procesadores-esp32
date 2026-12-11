"""Figura 50-fabrics: un nodo Matter en tres fabrics a la vez.

Cada fabric tiene su CA raíz (RCAC) y da al nodo su propio NOC, su
ID de nodo y sus entradas de ACL; un controlador no ve las
credenciales de los otros. El número de fabrics lo limita el
firmware: CONFIG_MAX_FABRICS=5 en el sdkconfig de 3.3.13. Por
encima, la cadena de atestación (DAC -> PAI -> PAA), que es del
fabricante y no cambia. Fuente: Matter Core Specification 1.2,
§6.2 (atestación) y §6.4 (credenciales operativas).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

AQUI = Path(__file__).resolve().parent


def caja(ax, x, y, w, h, texto, gris="white", negrita=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.008,rounding_size=0.02",
                                facecolor=gris, edgecolor="black", lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=7, fontweight="bold" if negrita else "normal")


fig, ax = plt.subplots(figsize=(4.7, 3.0))
caja(ax, 0.30, 0.42, 0.40, 0.20, "Nodo 50a\nDAC (único, de fábrica)",
     "0.8", True)
caja(ax, 0.30, 0.80, 0.40, 0.14, "PAA  →  PAI  →  DAC  (atestación)",
     "0.92")
ax.annotate("", xy=(0.5, 0.62), xytext=(0.5, 0.80),
            arrowprops=dict(arrowstyle="-|>", lw=0.7,
                                color="black"))
fabrics = [("Fabric 1\nHome Assistant", 0.00),
           ("Fabric 2\nGoogle Home", 0.35),
           ("Fabric 3\nApple Home", 0.70)]
for texto, x in fabrics:
    caja(ax, x, 0.02, 0.30, 0.26,
         f"{texto}\nRCAC propia · NOC propio\nID de nodo · ACL", "white")
    ax.annotate("", xy=(x + 0.15, 0.28), xytext=(0.5, 0.42),
                arrowprops=dict(arrowstyle="-|>", lw=0.7,
                                color="black"))
ax.text(0.98, 0.52, "hasta 5 fabrics\n(CONFIG_MAX_FABRICS)",
        ha="right", fontsize=7, color="0.3")
ax.set_xlim(-0.01, 1.01)
ax.set_ylim(-0.01, 0.97)
ax.axis("off")
fig.tight_layout()
fig.savefig(AQUI / "png/50-fabrics.png", dpi=300)
