"""Figura 16-tren-rmt: tres símbolos RMT y los ticks que los miden.

Cada símbolo de 32 bits lleva dos mitades (nivel y duración en ticks
de 15 bits). Aquí, con el reloj de 8 MHz del proyecto 16a (tick de
125 ns), los bits 1, 0, 1 de un WS2812: (1, 6)(0, 4), (1, 3)(0, 7),
(1, 6)(0, 4).
"""
import matplotlib.pyplot as plt

import tiempos  # noqa: F401  (estilo común)

TICK = 0.125                       # µs
SIMBOLOS = [((1, 6), (0, 4)), ((1, 3), (0, 7)), ((1, 6), (0, 4))]

xs, ys, t = [0.0], [0], 0.0
for (l0, d0), (l1, d1) in SIMBOLOS:
    for nivel, d in ((l0, d0), (l1, d1)):
        xs += [t, t + d * TICK]
        ys += [nivel, nivel]
        t += d * TICK
xs.append(t + 0.3)
ys.append(0)

fig, ax = plt.subplots(figsize=(4.7, 1.9))
ax.plot(xs, ys, color="black", lw=1.0, drawstyle="default")
# rejilla de ticks
n_ticks = int(round(t / TICK))
for k in range(n_ticks + 1):
    ax.plot([k * TICK, k * TICK], [-0.28, -0.18], color="0.4", lw=0.5)
ax.text(t + 0.05, -0.23, "ticks de 125 ns", fontsize=7, va="center")
# límites de símbolo y rótulos
t = 0.0
for k, ((l0, d0), (l1, d1)) in enumerate(SIMBOLOS):
    ax.axvline(t, color="0.55", lw=0.6, ls=":")
    ax.text(t + d0 * TICK / 2, 1.12, f"{d0} t", ha="center",
            fontsize=7)
    ax.text(t + (d0 + d1 / 2) * TICK, 0.12, f"{d1} t", ha="center",
            fontsize=7)
    ax.text(t + (d0 + d1) * TICK / 2, 1.45,
            f"símbolo {k}: ({l0}, {d0}) ({l1}, {d1})", ha="center",
            fontsize=7)
    t += (d0 + d1) * TICK
ax.axvline(t, color="0.55", lw=0.6, ls=":")
ax.set_ylim(-0.45, 1.7)
ax.set_xlim(-0.1, t + 0.9)
ax.set_yticks([0, 1])
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
ax.set_xlabel("tiempo (µs)")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/16-tren-rmt.png", dpi=300)
