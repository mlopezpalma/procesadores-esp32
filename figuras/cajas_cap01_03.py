"""Ayuda común de los capítulos 1–3: cajas, flechas y estilo.

Estilo de la guía: negro y grises, 300 ppp, 4,7 in de ancho como
máximo y texto de 7 pt como mínimo.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

AQUI = Path(__file__).resolve().parent
PNG = AQUI / "png"
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans",
                     "savefig.dpi": 300, "axes.linewidth": 0.6})
GRIS = "0.82"
GRIS_OSCURO = "0.55"


def lienzo(ancho: float, alto: float):
    """Figura sin ejes con coordenadas en pulgadas (0…ancho, 0…alto)."""
    assert ancho <= 4.7
    fig = plt.figure(figsize=(ancho, alto))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, ancho)
    ax.set_ylim(0, alto)
    ax.axis("off")
    return fig, ax


def caja(ax, x, y, w, h, texto, *, relleno="white", negrita=False,
         tam=7.5, trazo=0.8, estilo="-"):
    """Rectángulo con texto centrado; (x, y) es la esquina inferior."""
    ax.add_patch(Rectangle((x, y), w, h, facecolor=relleno,
                           edgecolor="black", lw=trazo, ls=estilo))
    if texto:
        ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
                fontsize=tam, fontweight="bold" if negrita else "normal",
                linespacing=1.15)


def flecha(ax, x0, y0, x1, y1, *, doble=False, trazo=0.8,
           color="black"):
    estilo = "<|-|>" if doble else "-|>"
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=estilo,
                                 mutation_scale=7, lw=trazo,
                                 color=color, shrinkA=0, shrinkB=0))


def guardar(fig, nombre: str):
    PNG.mkdir(exist_ok=True)
    fig.savefig(PNG / nombre, dpi=300)
    plt.close(fig)
    print(PNG / nombre)
