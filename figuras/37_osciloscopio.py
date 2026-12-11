"""Figura 37.5 — Lo que dibuja el osciloscopio de 37d con la señal de prueba (simulación con los datos de cap37.py).

PWM de 1 kHz y 3,3 V filtrado por un RC de 10 kΩ y 100 nF (τ = 1 ms), muestreado a 20 kHz con 12 bits.
La traza empieza en el disparo (flanco de subida que cruza el nivel con 40 cuentas de histéresis):
arriba con la base ×1 (1,5 ms/div), abajo con ×10 (15 ms/div): un punto cada 500 µs, medio periodo,
y el diezmado sin filtro produce aliasing (la onda parece casi plana).
Salida: png/37-osciloscopio.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
FS, TAU, N = 20000, 1e-3, 4096
t = np.arange(0, 0.5, 1 / 200000)
pwm = (np.mod(t, 1e-3) < 0.5e-3) * 3.3
v = np.zeros_like(t)
for i in range(1, len(t)):
    v[i] = v[i - 1] + (pwm[i - 1] - v[i - 1]) * (t[1] - t[0]) / TAU
mues = np.round(v[::10][-N:] / 3.3 * 4095).astype(int)   # 20 kHz, régimen permanente
nivel, hist = 2048, 40


def disparo(x, n):
    armado = False
    for i in range(n):
        if x[i] < nivel - hist:
            armado = True
        elif armado and x[i] >= nivel:
            return i
    return 0


fig, ejes = plt.subplots(2, 1, figsize=(4.7, 2.8))
for ax, d in zip(ejes, (1, 10)):
    k = disparo(mues, N - 300 * d)
    y = mues[k:k + 300 * d:d]
    ax.plot(np.arange(300), y, color="black", lw=0.9)
    ax.axhline(nivel, color="0.6", lw=0.6, ls="--")
    for xx in range(0, 301, 30):
        ax.axvline(xx, color="0.85", lw=0.5)
    ax.set_xlim(0, 299)
    ax.set_ylim(0, 4095)
    ax.set_ylabel("cuentas")
    ax.set_title(f"base ×{d}: {1.5 * d:g} ms/div".replace(".", ","), fontsize=7.5)
ejes[-1].set_xlabel("punto de la traza (30 por división)")
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png" / "37-osciloscopio.png", dpi=300)
print("png/37-osciloscopio.png")
