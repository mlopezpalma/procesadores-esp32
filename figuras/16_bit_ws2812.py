"""Figura 16-bit-ws2812: el 0 y el 1 del WS2812B con sus ventanas.

Hoja de datos del WS2812B (Worldsemi): T0H 0,4 µs y T1H 0,8 µs con
±150 ns; T0L 0,85 µs y T1L 0,45 µs; TH + TL = 1,25 µs ± 600 ns.
Las franjas grises son las ventanas admitidas para el flanco de
bajada; entre ellas (0,55-0,65 µs) el pulso no es ni 0 ni 1 seguro.
"""
import matplotlib.pyplot as plt

import tiempos

fig, axs = plt.subplots(2, 1, figsize=(4.7, 2.4), sharex=True)
for ax, (nombre, th, tl) in zip(axs, (("bit 0", 0.40, 0.85),
                                      ("bit 1", 0.80, 0.45))):
    ax.axvspan(0.25, 0.55, color=tiempos.GRIS_CLARO, lw=0)
    ax.axvspan(0.65, 0.95, color=tiempos.GRIS_CLARO, lw=0)
    ax.plot([-0.2, 0, 0, th, th, th + tl, th + tl, 1.6],
            [0, 0, 1, 1, 0, 0, 1, 1], color="black", lw=1.0)
    ax.text(-0.18, 0.5, nombre, fontsize=7.5, va="center")
    ax.annotate("", (0, 1.2), (th, 1.2),
                arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(th / 2, 1.28, f"{th:.2f} µs".replace(".", ","),
            ha="center", fontsize=7)
    ax.annotate("", (th, -0.25), (th + tl, -0.25),
                arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(th + tl / 2, -0.55, f"{tl:.2f} µs".replace(".", ","),
            ha="center", fontsize=7)
    ax.set_ylim(-0.75, 1.75)
    ax.set_yticks([])
    for lado in ("left", "right", "top"):
        ax.spines[lado].set_visible(False)
axs[0].text(0.40, 1.62, "ventana del 0", ha="center", fontsize=7,
            color="0.3")
axs[0].text(0.80, 1.62, "ventana del 1", ha="center", fontsize=7,
            color="0.3")
axs[1].set_xlabel("tiempo (µs)")
axs[1].set_xlim(-0.2, 1.6)
axs[1].xaxis.set_major_formatter(
    plt.FuncFormatter(lambda x, _: f"{x:.1f}".replace(".", ",")))
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/16-bit-ws2812.png", dpi=300)
