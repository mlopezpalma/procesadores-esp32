"""Figura 10-rs232: el mismo byte en TTL de 3,3 V y en la línea RS-232.

El MAX3232 invierte y eleva los niveles: el 1 lógico (reposo, «mark»)
es una tensión negativa y el 0 («space») una positiva. Los niveles de
±5,5 V son un ejemplo típico de salida con carga; la norma admite
entre ±3 y ±15 V en el receptor.
"""
import matplotlib.pyplot as plt

from tiempos import senal

BAUD = 115200
tr = senal.senal_uart(b"K", BAUD, 64 * BAUD, reposo=1.0)
xs = [i / tr.fs * 1e6 for i in range(tr.n)]
ttl = [3.3 * v for v in tr.canales["TX"]]
rs = [-5.5 if v else 5.5 for v in tr.canales["TX"]]

fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.0), sharex=True,
                             gridspec_kw={"height_ratios": [1, 1.6]})
a1.step(xs, ttl, where="post", color="black", lw=0.9)
a1.set_ylim(-0.6, 4.2)
a1.set_yticks([0, 3.3])
a1.set_yticklabels(["0 V", "3,3 V"])
a1.set_title("TX del ESP32 (TTL de 3,3 V): reposo = 1 = alto",
             fontsize=7, loc="left")
a2.axhspan(3, 15, color="0.9", lw=0)
a2.axhspan(-15, -3, color="0.9", lw=0)
a2.step(xs, rs, where="post", color="black", lw=0.9)
a2.text(xs[-1], 9, " 0 (space)\n +3…+15 V", fontsize=7, va="center")
a2.text(xs[-1], -9, " 1 (mark)\n −3…−15 V", fontsize=7, va="center")
a2.text(xs[-1], 0, " ±3 V: zona\n no válida", fontsize=7, va="center",
        color="0.3")
a2.set_ylim(-15, 15)
a2.set_yticks([-15, -5.5, 0, 5.5, 15])
a2.set_yticklabels(["−15", "−5,5", "0", "+5,5", "+15"])
a2.set_ylabel("V")
a2.set_title("Línea RS-232 tras el MAX3232: invertida y bipolar",
             fontsize=7, loc="left")
a2.set_xlabel("tiempo (µs)")
for ax in (a1, a2):
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig("png/10-rs232.png", dpi=300)
