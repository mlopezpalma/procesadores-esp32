"""Figura 62-sondeo-aviso: cuándo se entera Home Assistant de un
cambio en la placa 62a. Arriba, la integración REST pregunta cada
30 s (scan_interval): el cambio se ve en la siguiente pregunta. Abajo,
el WebSocket de la integración propia lo avisa al momento. Los
instantes de los cambios son de ejemplo.
"""
import matplotlib.pyplot as plt

from _mensajes import guardar

T = 30
cambios = [7, 38, 66, 100]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 2.2), sharex=True)
for ax, titulo in ((a1, "Sondeo REST cada 30 s"),
                   (a2, "Aviso por WebSocket")):
    ax.set_yticks([])
    ax.set_ylim(0, 1.4)
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    ax.text(0, 1.25, titulo, fontsize=7.5, weight="bold")
    for c in cambios:
        ax.annotate("", xy=(c, 0.55), xytext=(c, 1.0),
                    arrowprops=dict(arrowstyle="-|>", lw=0.8,
                                    color="black"))
for k in range(0, 121, T):
    a1.plot([k, k], [0, 0.45], color="0.45", lw=1.2)
for c in cambios:
    visto = (c // T + 1) * T
    a1.plot([c, visto], [0.3, 0.3], color="black", lw=2.2)
    a1.text((c + visto) / 2, 0.08, f"{visto - c} s", ha="center",
            fontsize=7)
    a2.plot([c, c + 0.8], [0.3, 0.3], color="black", lw=2.2)
a1.text(121, 0.25, "preguntas", fontsize=7, color="0.35", va="center")
a2.text(c + 3, 0.3, "≈ ms", fontsize=7, va="center")
a2.set_xlabel("Tiempo (s); flecha = cambio en la placa; barra = retraso")
a2.set_xlim(0, 130)
guardar(fig, "62-sondeo-aviso.png")
