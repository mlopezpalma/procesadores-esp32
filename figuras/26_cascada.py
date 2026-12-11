"""Figura 26.7 — Control en cascada posición → velocidad → corriente, simulado.

Escalón de posición de 3 rad en el eje de salida. Lazo de posición P (kp = 20 s⁻¹, 200 Hz,
límite 15 rad/s), de velocidad PI (kp = 0,3 A·s/rad, ki = 7,5 A/rad, 1 kHz, límite 3 A) y de
corriente PI (kp = 1,5 V/A, ki = 2000 V/(A·s), 10 kHz, límite 12 V). Salida: png/26-cascada.png.
"""
from _control_comun import PNG, limpiar, plt
from control.motor import MOTOR_EJEMPLO as M
from control.pid import PID, simular_cascada

cp = PID(20.0, 0, 0, 5e-3, -15, 15)
cv = PID(0.3, 7.5, 0, 1e-3, -3, 3)
cc = PID(1.5, 2000.0, 0, 1e-4, -12, 12)
d = simular_cascada(M, cp, cv, cc, lambda t: 3.0 if t >= 0.01 else 0.0, 0.5, 1e-4)
t = d["t"] * 1e3
fig, ejes = plt.subplots(3, 1, figsize=(4.7, 3.8), sharex=True)
ejes[0].plot(t, d["r"], color="0.6", ls="--", lw=0.9, label="referencia")
ejes[0].plot(t, d["theta"], color="black", lw=1.0, label="posición")
ejes[0].set_ylabel("θ (rad)")
ejes[0].legend(fontsize=7, frameon=False, loc="lower right")
ejes[1].plot(t, d["r_vel"], color="0.6", ls="--", lw=0.9, label="pedida por posición")
ejes[1].plot(t, d["w"], color="black", lw=1.0, label="medida")
ejes[1].set_ylabel("ω (rad/s)")
ejes[1].legend(fontsize=7, frameon=False, loc="upper right")
ejes[2].plot(t, d["r_cor"], color="0.6", ls="--", lw=0.9, label="pedida por velocidad")
ejes[2].plot(t, d["i"], color="black", lw=0.8, label="medida")
ejes[2].set_ylabel("i (A)")
ejes[2].set_xlabel("t (ms)")
ejes[2].legend(fontsize=7, frameon=False, loc="upper right")
for ax in ejes:
    limpiar(ax)
fig.tight_layout()
salida = PNG / "26-cascada.png"
fig.savefig(salida, dpi=300)
print(salida)
