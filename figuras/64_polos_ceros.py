"""Figura 64 — Polos (×) y ceros (○) en el plano z de tres filtros con
fs = 16 kHz y corte a 3,5 kHz: Butterworth y Chebyshev I (0,5 dB) de
orden 4, y un notch de 50 Hz (Audio EQ Cookbook, Q = 30) a 48 kHz,
con su detalle cerca de z = 1 (polo en r = 0,99989, cero en r = 1). La distancia de un punto e^(jω) de la
circunferencia a ceros y polos da el módulo de H. Salida:
png/64-polos-ceros.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from dsp import diseno  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
casos = [("Butterworth 4", diseno.iir_sos("butter", 4, 3500, 16000)),
         ("Chebyshev I 4", diseno.iir_sos("cheby1", 4, 3500, 16000,
                                          rizado_db=0.5)),
         ("Notch 50 Hz (detalle)",
          diseno.biquad_rbj("notch", 50, 48000, 30)[None, :])]
fig, ejes = plt.subplots(1, 3, figsize=(4.7, 1.9))
th = np.linspace(-np.pi, np.pi, 400001)   # fina cerca de z = 1
for ax, (nom, s) in zip(ejes, casos):
    z, p = diseno.polos_ceros(s)
    ax.plot(np.cos(th), np.sin(th), color="0.6", lw=0.7)
    ax.plot(z.real, z.imag, "o", mfc="white", mec="black", ms=4)
    ax.plot(p.real, p.imag, "x", color="black", ms=4)
    ax.axhline(0, color="0.8", lw=0.5)
    ax.axvline(0, color="0.8", lw=0.5)
    ax.set_title(nom, fontsize=7.5)
    if "Notch" in nom:            # ejes con escalas distintas
        ax.set_xlim(0.99975, 1.00005)
        ax.set_ylim(-0.008, 0.008)
        ax.set_xticks([0.9998, 1.0])
        ax.set_xticklabels(["0,9998", "1"])
        ax.set_yticks([-0.0065, 0, 0.0065])
        ax.set_yticklabels(["−0,0065", "0", "0,0065"])
    else:
        ax.set_aspect("equal")
        ax.set_xlim(-1.2, 1.2)
        ax.set_ylim(-1.2, 1.2)
        ax.set_xticks([-1, 0, 1])
        ax.set_yticks([-1, 0, 1])
    ax.tick_params(labelsize=7)
ejes[0].set_ylabel("Im z")
for ax in ejes:
    ax.set_xlabel("Re z")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "64-polos-ceros.png"
fig.savefig(salida, dpi=300)
print(salida)
