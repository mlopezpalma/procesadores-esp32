"""Figura 75 — Probabilidad de persona en una escena y lo que decide la placa.

Escena de vigilancia.simulada (vacía, una persona 6 s y vacía), analizada cada 200 ms con
vigilancia.decision: umbrales alto y bajo, imágenes por encima del alto, inicio, fotos y fin del
evento. Salida: png/75-decision.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
from vigilancia.decision import FIN, FOTO, INICIO, Decision, Entrada, Parametros  # noqa: E402
from vigilancia.simulada import escena  # noqa: E402

ps = escena()
# un falso positivo suelto en la escena vacía, para que se vea que no dispara
ps[6] = 0.72
par = Parametros()
d = Decision(par)
t = np.arange(len(ps)) * 0.2
acc = [d.paso(Entrada(int(round(x * 1000)), float(p))) for x, p in zip(t, ps)]

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.5))
ax.plot(t, ps, "-", color="0.55", lw=0.9)
ax.plot(t, ps, "o", color="0.2", ms=2.2)
ax.axhline(par.umbral_alto, color="0", lw=0.8, ls="--")
ax.axhline(par.umbral_bajo, color="0.4", lw=0.8, ls=":")
ax.text(t[-1], par.umbral_alto + 0.02, "umbral alto 0,60", ha="right", fontsize=7)
ax.text(t[-1], par.umbral_bajo + 0.02, "umbral bajo 0,40", ha="right", fontsize=7)
ini = [x for x, a in zip(t, acc) if a & INICIO]
fin = [x for x, a in zip(t, acc) if a & FIN]
fotos = [x for x, a in zip(t, acc) if a & FOTO]
ax.axvspan(ini[0], fin[0], color="0.88", zorder=0)
for x in fotos:
    ax.plot([x], [1.04], "v", color="0", ms=4)
ax.text((ini[0] + fin[0]) / 2, 1.1, "evento: inicio … fin (5 s sin p ≥ 0,40)", ha="center", fontsize=7)
ax.annotate("falso positivo suelto:\nno dispara (hacen falta 3 de 5)", xy=(t[6], ps[6]),
            xytext=(0.3, 0.45), fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.6))
ax.text(fotos[-1] + 0.3, 1.035, "fotos", fontsize=7, va="center")
ax.set_xlabel("tiempo (s)")
ax.set_ylabel("probabilidad de persona")
ax.set_ylim(0, 1.18)
ax.set_xlim(0, t[-1])
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(AQUI / "png" / "76-decision.png", dpi=300)
print("png/75-decision.png")
