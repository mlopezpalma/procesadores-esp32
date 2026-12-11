"""Figura 5.2 — Resolución máxima del LEDC según la frecuencia del PWM.

Calculada con la misma fórmula que repo/calculos/cap05.py: bits = min(tope, floor(log2(f_reloj / f_pwm))).
Relojes de ledcAttach() en el núcleo 3.3.13: 80 MHz (ESP32), 40 MHz (S2, S3, C3, C6) y 32 MHz (H2).
Topes de soc_caps.h: 20 bits (ESP32, C6, H2) y 14 bits (S2, S3, C3). Salida: png/05-resolucion.png.
"""
from pathlib import Path
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
f = np.logspace(1, 7, 600)
casos = [("ESP32 (80 MHz, tope 20)", 80e6, 20, "-", "black"),
         ("C6 (40 MHz, tope 20)", 40e6, 20, "--", "0.35"),
         ("S2, S3, C3 (40 MHz, tope 14)", 40e6, 14, ":", "black"),
         ("H2 (32 MHz, tope 20)", 32e6, 20, "-.", "0.55")]
fig, ax = plt.subplots(figsize=(4.7, 2.8))
for nombre, clk, tope, ls, col in casos:
    bits = [min(tope, math.floor(math.log2(clk / x))) for x in f]
    ax.step(f, bits, where="post", ls=ls, color=col, lw=1.0, label=nombre)
ax.set_xscale("log")
ax.set_xlabel("Frecuencia del PWM (Hz)")
ax.set_ylabel("Bits de resolución máximos")
ax.set_yticks(range(0, 22, 2))
ax.grid(True, which="major", color="0.85", lw=0.5)
for x, txt in ((50, "servo\n50 Hz"), (5e3, "LED\n5 kHz"), (20e3, "motor\n20 kHz")):
    ax.axvline(x, color="0.7", lw=0.6)
    ax.text(x * 1.1, 1, txt, fontsize=7, color="0.3")
ax.legend(fontsize=7, frameon=False, loc="upper right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "05-resolucion.png"
fig.savefig(salida, dpi=300)
print(salida)
