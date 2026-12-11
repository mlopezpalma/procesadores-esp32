"""Figura 42-keepalive: PINGREQ cuando no hay tráfico, corte del cliente
y last will publicado por el broker tras 1,5 × keep alive.

Keep alive de 15 s (proyecto 42a): el broker espera hasta 22,5 s
(OASIS MQTT 3.1.1, §3.1.2.10).
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS, GRIS_CLARO, guardar

KA = 15
fig, ax = plt.subplots(figsize=(4.7, 1.9))
eventos = [(0, "CONNECT\n(will: offline)"), (10, "PUBLISH"),
           (25, "PINGREQ"), (40, "PINGREQ")]
for t, txt in eventos:
    ax.annotate("", xy=(t, 0.9), xytext=(t, 1.5),
                arrowprops=dict(arrowstyle="-|>", lw=0.8, color="black"))
    ax.text(t, 1.55, txt, ha="center", va="bottom", fontsize=7)
ax.plot([47, 47], [0.0, 1.5], color="black", lw=1.4)
ax.text(47, 1.55, "se va\nla luz", ha="center", va="bottom", fontsize=7,
        weight="bold")
ax.add_patch(plt.Rectangle((40, 0.15), 1.5 * KA, 0.3, color=GRIS_CLARO,
                           lw=0))
ax.text(40 + 0.75 * KA, -0.05, "1,5 × 15 s = 22,5 s sin oír nada",
        ha="center", va="top", fontsize=7)
ax.annotate("", xy=(62.5, 0.5), xytext=(62.5, 1.3),
            arrowprops=dict(arrowstyle="-|>", lw=0.8, ls="--",
                            color="black"))
ax.text(62.5, 1.35, "broker: PUBLISH\nestado = offline", ha="center",
        va="bottom", fontsize=7)
for t in range(0, 70, 15):
    ax.axvline(t, color=GRIS, lw=0.3, ls=":")
ax.set_xlim(-3, 70)
ax.set_ylim(-0.5, 2.3)
ax.set_yticks([])
ax.set_xlabel("tiempo (s); keep alive = 15 s")
for lado in ("left", "right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "42-keepalive.png")
