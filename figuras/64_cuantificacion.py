"""Figura 64 — Por qué un IIR de orden alto no se implementa en forma
directa. Chebyshev I de orden 10 (0,1 dB, corte a 200 Hz, fs = 16 kHz):
polos exactos (del diseño en ceros y polos), polos con los coeficientes del denominador redondeados
a float32 en forma directa (alguno sale fuera de la circunferencia: el
filtro es inestable) y polos de las 5 secciones de segundo orden con
coeficientes Q14 (prácticamente en su sitio). Cálculo con numpy.
Salida: png/64-cuantificacion.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from dsp import diseno  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
b, a = signal.cheby1(10, 0.1, 200, fs=16000)
p0 = signal.cheby1(10, 0.1, 200, fs=16000, output="zpk")[1]
p32 = np.roots(a.astype(np.float32).astype(float))
s = diseno.iir_sos("cheby1", 10, 200, 16000, rizado_db=0.1)
_, pq = diseno.polos_ceros(diseno.sos_de_q14(diseno.a_q14(s)))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.4))
th = np.linspace(-np.pi, np.pi, 200001)
for ax, (lim_x, lim_y) in ((a1, ((-0.3, 1.4), (-0.85, 0.85))),
                           (a2, ((0.96, 1.005), (-0.09, 0.09)))):
    ax.plot(np.cos(th), np.sin(th), color="0.6", lw=0.7)
    ax.plot(p0.real, p0.imag, "x", color="black", ms=5,
            label="exactos")
    ax.plot(p32.real, p32.imag, "o", mfc="none", mec="0.4", ms=4,
            label="forma directa, float32")
    ax.plot(pq.real, pq.imag, "+", color="black", ms=6,
            label="5 SOS en Q14")
    ax.set_xlim(*lim_x)
    ax.set_ylim(*lim_y)
    ax.set_xlabel("Re z")
a1.set_ylabel("Im z")
a1.set_aspect("equal")
a2.set_title("detalle cerca de z = 1", fontsize=7.5)
a1.legend(fontsize=6.8, frameon=False, loc="upper left")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "64-cuantificacion.png"
fig.savefig(salida, dpi=300)
print(salida)
