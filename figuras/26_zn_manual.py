"""Figura 26.5 — Ziegler-Nichols frente a la sintonía manual del libro.

Escalón de 10 rad/s. PI y PID de Ziegler-Nichols calculados con la Ku y la Tu del lazo
simulado, y PI manual (kp = 0,6; ki = 40). Arriba la velocidad, abajo la tensión.
Salida: png/26-zn-manual.png.
"""
from _control_comun import ESTILOS, GRISES, PNG, limpiar, plt
from control.motor import MOTOR_EJEMPLO as M
from control.pid import PID, ganancia_ultima, simular_velocidad, ziegler_nichols

ku, tu = ganancia_ultima(M, 1e-3, 10)
casos = [("PI de Z-N", PID(*ziegler_nichols(ku, tu, "PI"), 1e-3, -12, 12)),
         ("PID de Z-N", PID(*ziegler_nichols(ku, tu, "PID"), 1e-3, -12, 12, tf=0.005)),
         ("PI manual", PID(0.6, 40, 0, 1e-3, -12, 12))]
ref = lambda t: 10.0 if t >= 0.01 else 0.0
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.4), sharex=True)
for j, (nombre, c) in enumerate(casos):
    d = simular_velocidad(M, c, ref, 0.15, 1e-3, ventana=10)
    a1.plot(d["t"] * 1e3, d["w"], color=GRISES[j], ls=ESTILOS[j], lw=1.0, label=nombre)
    a2.plot(d["t"] * 1e3, d["u"], color=GRISES[j], ls=ESTILOS[j], lw=1.0)
a1.axhline(10, color="0.7", lw=0.6, ls=":")
a1.set_ylabel("ω (rad/s)")
a1.legend(fontsize=7, frameon=False, loc="lower right")
a2.set_ylabel("u (V)")
a2.set_xlabel("t (ms)")
for ax in (a1, a2):
    limpiar(ax)
fig.tight_layout()
salida = PNG / "26-zn-manual.png"
fig.savefig(salida, dpi=300)
print(salida)
