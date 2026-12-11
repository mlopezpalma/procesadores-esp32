"""Figura 10-trama: una trama UART 8N1 bit a bit (byte 0x4B = 'K').

La onda sale del generador del libro (senal_uart) a 115200 baudios.
Se rotulan las fases (inicio, b0…b7, parada), los niveles y las
duraciones de un bit y de la trama completa.
"""
import matplotlib.pyplot as plt

from tiempos import GRIS_CLARO, senal

BAUD = 115200
TB = 1e6 / BAUD                       # µs por bit
tr = senal.senal_uart(b"K", BAUD, 64 * BAUD, reposo=1.5)
xs = [i / tr.fs * 1e6 for i in range(tr.n)]
ys = tr.canales["TX"]

fig, ax = plt.subplots(figsize=(4.7, 2.0))
ax.step(xs, ys, where="post", color="black", lw=1.0)
t0 = 1.5 * TB
nombres = ["inicio"] + [f"b{k}" for k in range(8)] + ["parada"]
for k, nom in enumerate(nombres):
    a = t0 + k * TB
    if k % 2 == 0:
        ax.axvspan(a, a + TB, ymin=0.22, ymax=0.78, color=GRIS_CLARO,
                   lw=0, zorder=0)
    ax.text(a + TB / 2, 1.18, nom, ha="center", fontsize=7,
            rotation=0 if len(nom) < 3 else 90, va="bottom")
    if 1 <= k <= 8:
        ax.text(a + TB / 2, -0.32, str(ys[int((a + TB / 2) * tr.fs
                                               / 1e6)]),
                ha="center", fontsize=7, color="0.3")
# cotas de duración
y = -0.62
ax.annotate("", (t0, y), (t0 + TB, y),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(t0 + TB / 2, y - 0.08, f"1 bit = {TB:.2f} µs".replace(".", ","),
        ha="left", va="top", fontsize=7)
y2 = -1.05
ax.annotate("", (t0, y2), (t0 + 10 * TB, y2),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(t0 + 5 * TB, y2 - 0.08,
        f"trama 8N1 = 10 bits = {10 * TB:.1f} µs".replace(".", ","),
        ha="center", va="top", fontsize=7)
ax.text(xs[-1], 1.0, " 1 = 3,3 V\n (reposo)", fontsize=7, va="center")
ax.text(xs[-1], 0.0, " 0 = 0 V", fontsize=7, va="center")
ax.set_xlim(0, xs[-1])
ax.set_ylim(-1.45, 1.75)
ax.set_yticks([])
for lado in ("left", "right", "top"):
    ax.spines[lado].set_visible(False)
ax.set_xlabel("tiempo (µs)")
fig.tight_layout()
fig.savefig("png/10-trama.png", dpi=300)
