"""Figura 10-rs485: un byte por RS-485 semidúplex.

DE (habilitación del emisor) sube antes del bit de inicio y baja
tras el bit de parada; lo gobierna la UART del ESP32 en modo
UART_MODE_RS485_HALF_DUPLEX por su pin RTS. Niveles de ejemplo:
A y B oscilan entre ≈1 V y ≈3 V (diferencia ±2 V con 60 Ω de
carga). Con DE a 0 nadie conduce: la polarización de reposo deja
una diferencia positiva (aquí +0,24 V) por encima de +200 mV.
"""
import matplotlib.pyplot as plt

from tiempos import senal

BAUD = 115200
TB = 1e6 / BAUD
tr = senal.senal_uart(b"K", BAUD, 64 * BAUD, reposo=2.0)
xs = [i / tr.fs * 1e6 for i in range(tr.n)]
tx = tr.canales["TX"]
de = [1 if 1.0 * TB <= x < 12.0 * TB else 0 for x in xs]
va, vb = [], []
for x, b, d in zip(xs, tx, de):
    if d:
        va.append(3.0 if b else 1.0)
        vb.append(1.0 if b else 3.0)
    else:                               # alta impedancia + polarización
        va.append(2.12)
        vb.append(1.88)
dif = [a - b for a, b in zip(va, vb)]

fig, axs = plt.subplots(4, 1, figsize=(4.7, 4.0), sharex=True,
                        gridspec_kw={"height_ratios": [0.7, 0.7, 1.3,
                                                       1.4]})
axs[0].step(xs, tx, where="post", color="black", lw=0.9)
axs[0].set_title("TX del ESP32 (TTL)", fontsize=7, loc="left", pad=1)
axs[1].step(xs, de, where="post", color="black", lw=0.9)
axs[1].set_title("DE = /RE (pin RTS de la UART)", fontsize=7,
                 loc="left", pad=1)
for ax in axs[:2]:
    ax.set_yticks([0, 1])
    ax.set_ylim(-0.3, 1.4)
axs[2].step(xs, va, where="post", color="black", lw=0.9, label="A")
axs[2].step(xs, vb, where="post", color="0.55", lw=0.9, ls="--",
            label="B")
axs[2].legend(fontsize=7, loc="upper right", frameon=False, ncol=2)
axs[2].set_ylim(0, 4.2)
axs[2].set_yticks([1, 2, 3])
axs[2].set_ylabel("V")
axs[2].set_title("Tensiones de A y B respecto a masa", fontsize=7,
                 loc="left", pad=1)
axs[3].axhspan(-0.2, 0.2, color="0.88", lw=0)
axs[3].step(xs, dif, where="post", color="black", lw=0.9)
axs[3].text(xs[-1], 0, " ±200 mV:\n indefinido", fontsize=7,
            va="center")
axs[3].text(0.3, -1.6, "reposo\npolarizado", fontsize=7)
axs[3].set_ylim(-2.6, 2.6)
axs[3].set_yticks([-2, 0, 2])
axs[3].set_ylabel("V")
axs[3].set_title("Diferencia A − B (lo que mira el receptor)",
                 fontsize=7, loc="left", pad=1)
axs[3].set_xlabel("tiempo (µs)")
for ax in axs:
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig("png/10-rs485.png", dpi=300)
