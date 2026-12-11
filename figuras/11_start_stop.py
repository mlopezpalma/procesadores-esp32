"""Figura 11-start-stop: condiciones de START y STOP en detalle.

SDA solo cambia con SCL a 0; si cambia con SCL a 1 es una condición:
bajada = START, subida = STOP. Cada bit se lee en la subida de SCL.
"""
import matplotlib.pyplot as plt

import tiempos  # noqa: F401  (estilo común)
from tiempos import senal

F = 100e3
T = 1 / F
traza = senal.senal_i2c([senal.TransaccionI2C(0x50, b"\x01")], F, 8e6)
fs = traza.fs
scl, sda = traza.canales["SCL"], traza.canales["SDA"]
n = traza.n
fig, ejes = plt.subplots(1, 2, figsize=(4.7, 1.9), sharey=True)
ventanas = [(0.5 * T, 3.2 * T, "START y primeros bits"),
            (traza.duracion - 3.4 * T, traza.duracion - 0.3 * T,
             "ACK final y STOP")]
for ax, (a, b, titulo) in zip(ejes, ventanas):
    i0, i1 = int(a * fs), min(n, int(b * fs))
    xs = [i / fs * 1e6 for i in range(i0, i1)]
    ax.step(xs, [2 + v for v in scl[i0:i1]], where="post",
            color="black", lw=0.9)
    ax.step(xs, [v for v in sda[i0:i1]], where="post",
            color="black", lw=0.9)
    for i in range(i0 + 1, i1):
        if scl[i - 1] == 0 and scl[i] == 1:     # muestreo
            ax.axvline(i / fs * 1e6, color="0.6", lw=0.5, ls=":")
        if scl[i] == 1 and sda[i] != sda[i - 1]:
            txt = "START" if sda[i] == 0 else "STOP"
            ax.annotate(txt, (i / fs * 1e6, 0.5),
                        xytext=(i / fs * 1e6, -0.55), ha="center",
                        fontsize=7, arrowprops={"arrowstyle": "->",
                                                "lw": 0.6})
    ax.set_title(titulo, fontsize=7.5)
    ax.set_xlabel("tiempo (µs)")
    ax.set_yticks([0.5, 2.5])
    ax.set_yticklabels(["SDA", "SCL"])
    ax.set_ylim(-1.0, 3.3)
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
fig.text(0.5, 0.01, "líneas de puntos: subida de SCL, donde se lee "
         "SDA", ha="center", fontsize=7, color="0.3")
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(tiempos.AQUI / "png/11-start-stop.png", dpi=300)
