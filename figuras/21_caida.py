"""Figura 21-caida: módulo de la aceleración de un ADXL345 que cae
1 m sobre un cojín (señal sintética). En reposo mide 1 g; en caída
libre, 0 g. El sensor levanta FREE_FALL cuando los tres ejes llevan
TIME_FF = 100 ms por debajo de THRESH_FF ≈ 0,44 g, y SINGLE_TAP
cuando el golpe pasa de THRESH_TAP = 3 g durante menos de DUR = 10 ms.
"""
import matplotlib.pyplot as plt
import numpy as np

import tiempos

fs = 400.0
t = np.arange(0, 1.0, 1 / fs)
tc = np.sqrt(2 * 1.0 / 9.80665)           # duración de la caída
a = np.ones_like(t)
caida = (t >= 0.2) & (t < 0.2 + tc)
a[caida] = 0.03
golpe = (t >= 0.2 + tc) & (t < 0.2 + tc + 0.008)
a[golpe] = 6.0
tras = t >= 0.2 + tc + 0.008
a[tras] = 1 + 0.4 * np.exp(-(t[tras] - t[tras][0]) / 0.03) * np.cos(
    2 * np.pi * 25 * (t[tras] - t[tras][0]))
fig, ax = plt.subplots(figsize=(4.7, 2.3))
ax.plot(t * 1000, a, color="black", lw=0.8, drawstyle="steps-post")
ax.axhline(0.4375, color="0.5", lw=0.6, ls="--")
ax.text(5, 0.55, "THRESH_FF ≈ 0,44 g", fontsize=7)
ax.axhline(3.0, color="0.5", lw=0.6, ls="--")
ax.text(5, 3.12, "THRESH_TAP = 3 g", fontsize=7)
ax.axvspan(200, 300, color="0.88", lw=0)
ax.text(250, 1.6, "TIME_FF\n100 ms", ha="center", fontsize=7)
ax.annotate("FREE_FALL", (300, 0.05), (360, 1.8), fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.6))
ax.annotate("SINGLE_TAP", ((0.2 + tc) * 1000, 5.5),
            ((0.2 + tc) * 1000 + 70, 5.0), fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.6))
ax.annotate("", (200, -0.45), ((0.2 + tc) * 1000, -0.45),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text((0.2 + tc / 2) * 1000, -0.6, f"caída de 1 m: {tc * 1000:.0f} ms",
        ha="center", va="top", fontsize=7)
ax.set_ylim(-1.2, 6.5)
ax.set_xlim(0, 1000)
ax.set_xlabel("tiempo (ms)")
ax.set_ylabel("|a| (g)")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/21-caida.png", dpi=300)
