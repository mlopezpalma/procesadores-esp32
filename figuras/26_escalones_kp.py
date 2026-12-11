"""Figura 26.4 — Escalón de velocidad de 10 rad/s con distintas ganancias.

Arriba, solo P (kp = 0,3; 0,6 y 1,2 V·s/rad): cuanto más kp, menos error permanente, pero
nunca cero. Abajo, PI con kp = 0,6 y ki = 20, 40 y 80 V/rad: la integral anula el error y, si
es demasiado fuerte, sobreoscila. Motor del capítulo 25, lazo a 1 kHz, velocidad por diferencia
sobre 10 ms. Salida: png/26-escalones-kp.png.
"""
from _control_comun import ESTILOS, GRISES, PNG, limpiar, plt
from control.motor import MOTOR_EJEMPLO as M
from control.pid import PID, simular_velocidad

ref = lambda t: 10.0 if t >= 0.01 else 0.0
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.6), sharex=True)
for j, kp in enumerate((0.3, 0.6, 1.2)):
    d = simular_velocidad(M, PID(kp, 0, 0, 1e-3, -12, 12), ref, 0.2, 1e-3, ventana=10)
    a1.plot(d["t"] * 1e3, d["w"], color=GRISES[j], ls=ESTILOS[j], lw=1.0, label=f"kp = {kp}".replace(".", ","))
for j, ki in enumerate((20, 40, 80)):
    d = simular_velocidad(M, PID(0.6, ki, 0, 1e-3, -12, 12), ref, 0.2, 1e-3, ventana=10)
    a2.plot(d["t"] * 1e3, d["w"], color=GRISES[j], ls=ESTILOS[j], lw=1.0, label=f"ki = {ki}")
for ax, tit in ((a1, "Solo P"), (a2, "PI, kp = 0,6")):
    ax.axhline(10, color="0.7", lw=0.6, ls=":")
    ax.set_ylabel("ω (rad/s)")
    ax.set_title(tit, fontsize=7.5, loc="left")
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    limpiar(ax)
a2.set_xlabel("t (ms)")
fig.tight_layout()
salida = PNG / "26-escalones-kp.png"
fig.savefig(salida, dpi=300)
print(salida)
