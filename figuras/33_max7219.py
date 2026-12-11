"""Figura 33-max7219: multiplexado de las 8 filas (dígitos) del MAX7219.

Con el barrido típico de 800 Hz (hoja de datos 19-4452 Rev 6), cada
dígito se enciende 1/8 de 1,25 ms, unos 156 µs. Abajo, la corriente de
un LED con ISEG = 40 mA de pico: su media es 40/8 = 5 mA con la
intensidad máxima (31/32 del tiempo, que aquí se desprecia).
Salida: png/33-max7219.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
COMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
CICLO = 1.25                       # ms por barrido completo
TD = CICLO / 8                     # ms por dígito
fig, (ax, ai) = plt.subplots(2, 1, figsize=(4.7, 2.9), sharex=True,
                             gridspec_kw={"height_ratios": [2.4, 1]})
for d in range(8):
    tramos = [((c * CICLO) + d * TD, TD) for c in range(2)]
    ax.broken_barh(tramos, (7 - d - 0.35, 0.7), color="0.35")
ax.set_yticks(range(8))
ax.set_yticklabels([f"DIG{d}" for d in range(7, -1, -1)])
ax.set_ylim(-0.6, 7.9)
ax.axvline(CICLO, color="0.6", lw=0.6, ls=":")
ax.text(CICLO / 2, 7.95, "un barrido: 1,25 ms (800 Hz)", ha="center",
        va="bottom", fontsize=7)
ax.annotate("", (CICLO, 7.55), (CICLO + TD, 7.55),
            arrowprops={"arrowstyle": "<->", "lw": 0.6})
ax.text(CICLO + TD + 0.04, 7.55, "156 µs por dígito", va="center",
        fontsize=7)
# corriente de un LED de DIG2
t = [0, 2 * TD, 2 * TD, 3 * TD, 3 * TD, CICLO + 2 * TD, CICLO + 2 * TD,
     CICLO + 3 * TD, CICLO + 3 * TD, 2 * CICLO]
i = [0, 0, 40, 40, 0, 0, 40, 40, 0, 0]
ai.plot(t, i, color="black", lw=0.9)
ai.axhline(5, color="0.45", lw=0.8, ls="--")
ai.text(2 * CICLO, 7, "media 5 mA", ha="right", va="bottom", fontsize=7)
ai.set_ylabel("LED de DIG2\n(mA)")
ai.set_ylim(0, 48)
ai.set_yticks([0, 20, 40])
ai.set_xlabel("tiempo (ms)")
for a in (ax, ai):
    for lado in ("right", "top"):
        a.spines[lado].set_visible(False)
for _a in fig.axes:
    _a.xaxis.set_major_formatter(COMA)
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png/33-max7219.png", dpi=300)
