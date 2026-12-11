"""Figura 10-muestreo: deriva del punto de muestreo con error de baudios.

El receptor detecta el flanco de inicio con su reloj de 16 muestras
por bit y lee cada bit en su centro nominal (marcas). Si el
transmisor va un 3 % rápido, la marca del bit de parada cae a
9,5·3 % ≈ 0,29 bits del centro y todavía acierta; con un 7 %, la
lecturas de b6 y b7 caen en el bit siguiente: llega 0x95 y, como la
parada leída es 1, sin ningún aviso.
"""
import matplotlib.pyplot as plt

from tiempos import senal

BAUD = 115200
TB = 1e6 / BAUD
casos = [(0.0, "transmisor exacto"), (0.03, "transmisor +3 %"),
         (0.07, "transmisor +7 %")]
fig, axs = plt.subplots(3, 1, figsize=(4.7, 3.3), sharex=True)
for ax, (err, rotulo) in zip(axs, casos):
    tr = senal.senal_uart(b"\x55", BAUD, 64 * BAUD, error_baudios=err,
                          reposo=1.0)
    xs = [i / tr.fs * 1e6 for i in range(tr.n)]
    ax.step(xs, tr.canales["TX"], where="post", color="black", lw=0.9)
    t0 = 1.0 * TB / (1 + err)          # flanco real de inicio
    for k in range(10):
        tm = t0 + (k + 0.5) * TB        # centro según el receptor
        ax.plot([tm, tm], [-0.25, 1.25], color="0.45", lw=0.6, ls=":")
        idx = int(tm * tr.fs / 1e6)
        v = tr.canales["TX"][idx] if idx < tr.n else 1
        ax.plot(tm, v, "o", ms=2.5, color="black")
    ax.set_title(rotulo, fontsize=7, loc="left", pad=1)
    ax.set_yticks([])
    ax.set_ylim(-0.7, 1.4)
    for lado in ("left", "right", "top"):
        ax.spines[lado].set_visible(False)
axs[1].text(t0 + 10.2 * TB, 0.5, "todos los\nbits bien", fontsize=7,
            va="center")
axs[2].text(t0 + 10.2 * TB, 0.5, "b6 y b7 mal:\n0x95 sin\naviso", fontsize=7,
            va="center")
axs[2].set_xlabel("tiempo (µs)")
axs[2].set_xlim(0, 12.5 * TB)
fig.tight_layout()
fig.savefig("png/10-muestreo.png", dpi=300)
