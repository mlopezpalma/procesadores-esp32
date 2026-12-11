"""Ayuda común para dibujar diagramas de tiempos de buses (Parte II).

Las señales salen del generador del libro (python/decodificadores/
senal.py), así que el dibujo y el decodificador ven la misma traza.
Estilo de la guía: negro y grises, 300 ppp, 4,7 in de ancho como
máximo y texto de 7 pt como mínimo.

Uso desde un script de figura (repo/figuras/NN_nombre.py):

    from tiempos import senal, dibujar
    traza = senal.senal_uart(b"A", 9600, 16 * 9600)
    dibujar(traza, ["TX"], "png/10-trama.png", fases=[...])
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))

from decodificadores import senal  # noqa: E402,F401

plt.rcParams.update({
    "font.size": 7.5, "font.family": "DejaVu Sans",
    "axes.linewidth": 0.6, "xtick.major.width": 0.6,
    "ytick.major.width": 0.6, "savefig.dpi": 300,
})
GRIS = "0.55"
GRIS_CLARO = "0.88"


def dibujar(traza, canales, ruta_png, *, t0=0.0, t1=None,
            escala=1e6, unidad="µs", fases=(), marcas=(),
            ancho=4.7, alto_canal=0.55, nombres=None):
    """Dibuja los canales como ondas cuadradas apiladas.

    fases:  [(t_ini, t_fin, texto, canal)] -> recuadro gris con
            texto encima de ese canal (las duraciones se escriben
            en el texto).
    marcas: [(t, texto)] -> línea vertical de puntos con rótulo.
    Los tiempos van en segundos.
    """
    t1 = traza.duracion if t1 is None else t1
    i0, i1 = int(t0 * traza.fs), min(traza.n, int(t1 * traza.fs) + 1)
    n = len(canales)
    fig, ax = plt.subplots(figsize=(ancho, 0.45 + alto_canal * n))
    xs = [i / traza.fs * escala for i in range(i0, i1)]
    for k, c in enumerate(canales):
        y0 = (n - 1 - k) * 1.6
        ys = [y0 + v for v in traza.canales[c][i0:i1]]
        ax.step(xs, ys, where="post", color="black", lw=0.9)
        ax.text(t0 * escala, y0 + 0.5, (nombres or {}).get(c, c) + " ",
                ha="right", va="center", fontsize=7.5)
    for (ta, tb, texto, c) in fases:
        k = canales.index(c)
        y0 = (n - 1 - k) * 1.6
        ax.add_patch(plt.Rectangle((ta * escala, y0 - 0.05),
                                   (tb - ta) * escala, 1.1,
                                   color=GRIS_CLARO, zorder=0, lw=0))
        ax.text((ta + tb) / 2 * escala, y0 + 1.22, texto,
                ha="center", va="bottom", fontsize=7)
    for (t, texto) in marcas:
        ax.axvline(t * escala, color=GRIS, lw=0.6, ls=":")
        ax.text(t * escala, -0.45, texto, ha="center", va="top",
                fontsize=7, color="0.25")
    ax.set_xlim(t0 * escala, t1 * escala)
    ax.set_ylim(-0.6 if not marcas else -1.0, (n - 1) * 1.6 + 1.7)
    ax.set_yticks([])
    for lado in ("left", "right", "top"):
        ax.spines[lado].set_visible(False)
    ax.set_xlabel(f"tiempo ({unidad})")
    fig.tight_layout()
    ruta = Path(ruta_png)
    if not ruta.is_absolute():
        ruta = AQUI / ruta
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=300)
    plt.close(fig)
    return ruta
