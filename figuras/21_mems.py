"""Figura 21-mems: acelerómetro y giróscopo MEMS por dentro.

Izquierda: masa de prueba m sujeta por muelles (k) y frenada por el
aire (b); sus dedos forman con los dedos fijos dos condensadores,
C1 y C2. Si la masa se desplaza x hacia la derecha, d1 crece y d2
mengua: C1 baja y C2 sube. Derecha: giróscopo de masa vibrante; la
masa se excita en x con velocidad v; si el chip gira con Ω (eje z,
saliendo del papel), la fuerza de Coriolis −2m·Ω×v la empuja en y.
Dibujo esquemático, sin escala.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

import tiempos

fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.5),
                             gridspec_kw={"width_ratios": [1.25, 1]})


def muelle(ax, x0, x1, y, n=6, amp=0.12):
    xs = [x0 + (x1 - x0) * i / (2 * n) for i in range(2 * n + 1)]
    ys = [y + (amp if i % 2 else -amp) * (0 < i < 2 * n)
          for i in range(2 * n + 1)]
    ax.plot(xs, ys, color="black", lw=0.8)


def flecha(ax, x0, y0, x1, y1, txt, dx=0, dy=0.12):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1),
                                 arrowstyle="-|>", mutation_scale=7,
                                 color="black", lw=0.8))
    ax.text((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy, txt, ha="center",
            fontsize=7.5)


# --- acelerómetro ---
ax = a1
for x in (0.0, 4.6):  # anclajes
    ax.add_patch(Rectangle((x, 1.2), 0.3, 1.6, color="0.35"))
ax.add_patch(Rectangle((1.4, 1.5), 1.8, 1.0, fc="0.85", ec="black",
                       lw=0.8))
ax.text(2.3, 2.0, "m", ha="center", va="center", fontsize=9,
        style="italic")
muelle(ax, 0.3, 1.4, 2.3)
muelle(ax, 3.2, 4.6, 2.3)
ax.text(0.85, 2.5, "k/2", ha="center", fontsize=7)
ax.text(3.9, 2.5, "k/2", ha="center", fontsize=7)
# amortiguador b (pistón)
ax.plot([0.3, 0.75], [1.7, 1.7], color="black", lw=0.8)
ax.plot([0.75, 0.75, 1.1, 1.1, 0.75], [1.58, 1.82, 1.82, 1.58, 1.58],
        color="black", lw=0.8)
ax.plot([0.92, 1.4], [1.7, 1.7], color="black", lw=0.8)
ax.plot([0.92, 0.92], [1.62, 1.78], color="black", lw=0.8)
ax.text(0.92, 1.9, "b", ha="center", fontsize=7, style="italic")
# dedos móviles (abajo) y fijos
for xm in (1.65, 2.8):
    ax.add_patch(Rectangle((xm, 0.55), 0.12, 0.95, color="0.55"))
    ax.add_patch(Rectangle((xm - 0.42, 0.1), 0.12, 0.95,
                           color="black"))
    ax.add_patch(Rectangle((xm + 0.42, 0.1), 0.12, 0.95,
                           color="black"))
ax.text(1.4, -0.15, "C1", ha="center", fontsize=7)
ax.text(1.98, -0.15, "C2", ha="center", fontsize=7)
ax.annotate("", (1.35, 0.75), (1.65, 0.75),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(1.5, 0.4, "d₁", ha="center", fontsize=7)
ax.annotate("", (1.77, 0.75), (2.07, 0.75),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(1.92, 0.4, "d₂", ha="center", fontsize=7)
flecha(ax, 2.0, 2.85, 2.8, 2.85, "desplazamiento x", dy=0.08)
ax.set_xlim(-0.1, 5.0)
ax.set_ylim(-0.3, 3.3)
ax.set_title("Acelerómetro: masa, muelle y peine", fontsize=7.5)
ax.axis("off")

# --- giróscopo ---
ax = a2
ax.add_patch(Rectangle((1.0, 1.0), 1.4, 1.0, fc="0.85", ec="black",
                       lw=0.8))
ax.text(1.7, 1.5, "m", ha="center", va="center", fontsize=9,
        style="italic")
flecha(ax, 1.0, 2.25, 2.4, 2.25, "excitación: v (en x)")
flecha(ax, 2.55, 1.5, 2.55, 0.35, "", dy=0)
ax.text(2.65, 0.75, "Coriolis\nF = −2m·Ω×v", fontsize=7)
ax.add_patch(plt.Circle((0.45, 2.9), 0.16, fc="white", ec="black",
                        lw=0.8))
ax.plot([0.45], [2.9], "ko", ms=2)
ax.text(0.75, 2.85, "Ω (eje z)", fontsize=7)
for y in (0.95, 2.05):
    muelle(ax, 0.2, 1.0, y, n=4, amp=0.08)
ax.add_patch(Rectangle((0.0, 0.6), 0.2, 1.8, color="0.35"))
ax.text(1.7, 0.1, "detección en y", ha="center", fontsize=7)
ax.set_xlim(-0.1, 4.0)
ax.set_ylim(-0.3, 3.3)
ax.set_title("Giróscopo: masa vibrante", fontsize=7.5)
ax.axis("off")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/21-mems.png", dpi=300)
