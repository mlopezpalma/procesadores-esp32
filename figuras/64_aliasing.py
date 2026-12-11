"""Figura 64 — Aliasing visto en el espectro.

Arriba: un tono de 600 Hz y su muestreo a 1 kHz en el tiempo; las
muestras coinciden con las de un tono de 400 Hz. Abajo: el espectro
del tono muestreado (FFT de 1000 puntos con ventana de Hann) y las
réplicas del espectro alrededor de k·fs. Cálculo, no medida.
Salida: png/64-aliasing.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fs = 1000
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.6))
t = np.linspace(0, 0.01, 2000)
n = np.arange(0, 11)
a1.plot(t * 1000, np.cos(2 * np.pi * 600 * t), color="0.6", lw=0.8,
        label="600 Hz (señal real)")
a1.plot(t * 1000, np.cos(2 * np.pi * 400 * t), color="black", lw=0.8,
        ls="--", label="400 Hz (alias)")
a1.plot(n, np.cos(2 * np.pi * 600 * n / fs), "o", color="black",
        ms=3.5, label="muestras a 1 kHz")
a1.set_xlabel("Tiempo (ms)")
a1.set_ylabel("Amplitud")
a1.legend(fontsize=7, frameon=False, ncol=3, loc="upper center",
          bbox_to_anchor=(0.5, 1.28))
a1.spines[["top", "right"]].set_visible(False)

f = np.linspace(-1600, 1600, 3201)


def linea(fr, alto, **kw):
    a2.vlines(fr, 0, alto, **kw)


for k in (-1, 0, 1):
    linea([600 + k * fs, -600 + k * fs], 1, color="black", lw=1.2)
a2.axvspan(-500, 500, color="0.9", lw=0)
a2.text(0, 0.45, "banda de Nyquist\n|f| < fs/2 = 500 Hz", ha="center",
        fontsize=7)
for x0 in (-600, 600):
    a2.text(x0, 1.05, f"{x0} Hz", ha="center", fontsize=7)
for x0 in (-400, 400):
    a2.annotate("alias", (x0, 1), (x0, 1.45), ha="center", fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.6))
a2.set_xlim(-1600, 1600)
a2.set_ylim(0, 1.7)
a2.set_yticks([])
a2.set_xlabel("Frecuencia (Hz); el muestreo repite el espectro cada "
              "fs = 1000 Hz")
a2.spines[["top", "right", "left"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "64-aliasing.png"
fig.savefig(salida, dpi=300)
print(salida)
