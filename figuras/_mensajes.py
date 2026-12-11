"""Ayuda para diagramas de protocolos de red (capítulos 42 a 44).

Diagramas de secuencia (carriles verticales y flechas entre ellos) y
cajas con texto, en negro y grises, con el estilo común de tiempos.py.
"""
from __future__ import annotations

import matplotlib.pyplot as plt  # noqa: F401  (estilo de tiempos)

import tiempos  # noqa: F401  (rcParams del libro)

GRIS = "0.55"
GRIS_CLARO = "0.88"


def carriles(ax, nombres, xs, y_arriba, y_abajo):
    """Una línea vertical por participante con su nombre arriba."""
    for nombre, x in zip(nombres, xs):
        ax.plot([x, x], [y_abajo, y_arriba], color=GRIS, lw=0.8)
        ax.text(x, y_arriba + 0.15, nombre, ha="center", va="bottom",
                fontsize=7.5, weight="bold")


def flecha(ax, x0, x1, y, texto, discontinua=False, dy=0.0,
           lado="centro"):
    """Flecha de x0 a x1 a la altura y (bajando dy) con rótulo."""
    ax.annotate("", xy=(x1, y - dy), xytext=(x0, y),
                arrowprops=dict(arrowstyle="-|>", color="black",
                                lw=0.8, ls="--" if discontinua else "-",
                                shrinkA=0, shrinkB=0))
    xm = (x0 + x1) / 2 if lado == "centro" else x0
    ax.text(xm, y - dy / 2 + 0.07, texto, ha="center", va="bottom",
            fontsize=7)


def nota(ax, x, y, texto, ha="left"):
    ax.text(x, y, texto, ha=ha, va="center", fontsize=7, color="0.25",
            style="italic")


def caja(ax, x, y, w, h, texto, relleno=GRIS_CLARO, tam=7):
    ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=relleno,
                               edgecolor="black", lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=tam)


def limpiar(ax):
    ax.set_axis_off()


def guardar(fig, nombre):
    fig.savefig(tiempos.AQUI / "png" / nombre, dpi=300,
                bbox_inches="tight")
