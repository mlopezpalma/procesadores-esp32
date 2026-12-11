"""Figura 25.4 — Arranque del motor del libro a 12 V: escalón frente a rampa de 0,1 s.

Simulado con repo/python/control/motor.py (MOTOR_EJEMPLO, parámetros supuestos). Arriba, la corriente; abajo,
la velocidad en el eje de salida (reductora 30:1). Salida: png/25-arranque.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from control.motor import MOTOR_EJEMPLO as M, simular  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
dt, n = 1e-5, 15000
esc = simular(M, 12.0, dt, n)
ram = simular(M, lambda t: 12.0 * min(t / 0.1, 1.0), dt, n)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.0), sharex=True)
for d, estilo, nombre in ((esc, "-", "escalón de 12 V"), (ram, "--", "rampa de 0,1 s")):
    a1.plot(d["t"] * 1e3, d["i"], color="black", ls=estilo, lw=0.9, label=nombre)
    a2.plot(d["t"] * 1e3, d["w"] / M.N, color="black", ls=estilo, lw=0.9)
a1.set_ylabel("Corriente (A)")
a1.axhline(12.0 / M.R, color="0.6", lw=0.6, ls=":")
a1.text(110, 12.0 / M.R - 0.7, "V/R = 6 A", fontsize=7, color="0.3")
a1.legend(frameon=False, fontsize=7)
a2.set_ylabel("ω salida (rad/s)")
a2.set_xlabel("Tiempo (ms)")
for ax in (a1, a2):
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "25-arranque.png"
fig.savefig(salida, dpi=300)
print(salida)
