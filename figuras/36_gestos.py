"""Figura 36.4 — Gestos y antirrebote con la máquina de estados de gestos.h/gestos.py.

Tres trazos de ejemplo en el tiempo: un toque con dos cortes de 20 ms (el antirrebote de 40 ms los ignora),
un deslizamiento a la derecha (140 px en 150 ms) y un arrastre lento (100 px en 2 s), con el evento que se da.
Salida: png/36-gestos.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from tactil import gestos as G  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
casos = [("toque con rebotes", G.trazo(0, 50, 50, 51, 50, 200, cortes=(50, 60, 120, 130))),
         ("deslizamiento", G.trazo(0, 100, 50, 240, 52, 150)),
         ("arrastre lento", G.trazo(0, 50, 50, 150, 50, 2000))]
fig, ejes = plt.subplots(3, 1, figsize=(4.7, 3.4))
for ax, (nombre, m) in zip(ejes, casos):
    t = [s[0] for s in m]
    toca = [1 if s[1] else 0 for s in m]
    x = [s[2] if s[1] else None for s in m]
    ax.step(t, toca, where="post", color="0.6", lw=0.9, label="contacto")
    ax2 = ax.twinx()
    ax2.plot(t, [v if v is not None else float("nan") for v in x], "k.", ms=2)
    ax2.set_ylabel("x (px)", fontsize=7)
    ax.set_ylim(-0.2, 1.4)
    ax.set_yticks([0, 1])
    ax.set_ylabel(nombre, fontsize=7)
    for tt, ev in G.procesar(m):
        ax.annotate(G.NOMBRES[ev], xy=(tt, 1.05), xytext=(tt, 1.3), ha="center", fontsize=7,
                    arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.spines[["top"]].set_visible(False)
ejes[-1].set_xlabel("tiempo (ms)")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "36-gestos.png"
fig.savefig(salida, dpi=300)
print(salida)
