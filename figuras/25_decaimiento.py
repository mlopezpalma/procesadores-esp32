"""Figura 25.5 — Corriente del motor con PWM de 20 kHz al 30 %: decaimiento lento (freno) frente a rápido.

Simulado con simular_pwm() de repo/python/control/motor.py (MOTOR_EJEMPLO, diodos ideales). Se dibujan los
cuatro últimos periodos, ya en régimen. Salida: png/25-decaimiento.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from control.motor import MOTOR_EJEMPLO as M, simular_pwm  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
sub = 100
fig, ejes = plt.subplots(2, 1, figsize=(4.7, 2.9), sharex=True)
for ax, modo, titulo in zip(ejes, ("freno", "rueda_libre"),
                            ("decaimiento lento (freno en la parte apagada)",
                             "decaimiento rápido (rueda libre por los diodos)")):
    d = simular_pwm(M, 12.0, 0.3, 20e3, 0.12, modo=modo, sub=sub)
    t = (d["t"][-4 * sub:] - d["t"][-4 * sub]) * 1e6
    ax.plot(t, d["i"][-4 * sub:] * 1e3, color="black", lw=0.9)
    ax.set_ylabel("i (mA)")
    ax.set_title(f"{titulo}: ω = {d['w'][-1000:].mean():.0f} rad/s".replace(".", ","), fontsize=7.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_ylim(bottom=min(0, ax.get_ylim()[0]))
ejes[1].set_xlabel("Tiempo (µs)")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "25-decaimiento.png"
fig.savefig(salida, dpi=300)
print(salida)
