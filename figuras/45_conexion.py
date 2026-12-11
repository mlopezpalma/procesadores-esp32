"""Figura 45-conexion: eventos de conexión con intervalo de 30 ms y
latencia del periférico 2. El central (C) emite al principio de cada
evento; el periférico (P) contesta 150 µs después (T_IFS). Con
latencia 2, el periférico puede saltarse dos eventos seguidos si no
tiene nada que enviar. Si no oye nada durante el supervision timeout,
la conexión se da por perdida (Core 6.0, Vol 6 Part B §4.5).
Los paquetes se dibujan más anchos de lo que son (80 µs) para verse.
"""
import matplotlib.pyplot as plt

import tiempos

INT = 30
fig, ax = plt.subplots(figsize=(4.7, 1.9))
for i in range(10):
    t = i * INT
    ax.bar(t, 0.6, width=1.6, bottom=1.2, color="black", align="edge")
    despierto = i % 3 == 0
    if despierto:
        ax.bar(t + 2.2, 0.6, width=1.6, bottom=0.2, color="0.5",
               align="edge")
    else:
        ax.text(t + 1, 0.5, "·", ha="center", va="center", fontsize=9)
ax.text(-6, 1.5, "C", ha="right", va="center", fontsize=7.5)
ax.text(-6, 0.5, "P", ha="right", va="center", fontsize=7.5)
ax.annotate("", (INT, 2.0), (0, 2.0),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(INT / 2, 2.1, "intervalo 30 ms", ha="center", fontsize=7)
ax.annotate("", (3 * INT, -0.2), (0, -0.2),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(1.5 * INT, -0.55, "(1 + latencia) · intervalo = 90 ms",
        ha="center", fontsize=7)
ax.text(5.5 * INT, 2.1, "P salta los eventos con «·»", ha="center",
        fontsize=7)
ax.set_xlim(-12, 10 * INT)
ax.set_ylim(-0.9, 2.5)
ax.set_yticks([])
ax.set_xlabel("tiempo (ms)")
for lado in ("right", "top", "left"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/45-conexion.png", dpi=300)
