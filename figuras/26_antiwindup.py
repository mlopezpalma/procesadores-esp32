"""Figura 26.6 — El eje se frena (3 N·m en la salida) entre 0,2 y 0,5 s y luego se suelta.

PI manual (kp = 0,6; ki = 40) con referencia de 10 rad/s: sin anti-windup, con integración
condicional y en forma incremental. Arriba la velocidad, abajo la tensión.
Salida: png/26-antiwindup.png.
"""
from _control_comun import ESTILOS, GRISES, PNG, limpiar, plt
from control.motor import MOTOR_EJEMPLO as M
from control.pid import PID, PIDIncremental, simular_velocidad

frenazo = lambda t: 3.0 if 0.2 <= t < 0.5 else 0.0
casos = [("sin anti-windup", PID(0.6, 40, 0, 1e-3, -12, 12, antiwindup="no")),
         ("integración condicional", PID(0.6, 40, 0, 1e-3, -12, 12, antiwindup="condicional")),
         ("forma incremental", PIDIncremental(0.6, 40, 0, 1e-3, -12, 12))]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.4), sharex=True)
for j, (nombre, c) in enumerate(casos):
    d = simular_velocidad(M, c, 10.0, 0.9, 1e-3, ventana=10, tau_carga=frenazo)
    a1.plot(d["t"] * 1e3, d["w"], color=GRISES[j], ls=ESTILOS[j], lw=1.0, label=nombre)
    a2.plot(d["t"] * 1e3, d["u"], color=GRISES[j], ls=ESTILOS[j], lw=1.0)
for ax in (a1, a2):
    ax.axvspan(200, 500, color="0.92", lw=0)
    limpiar(ax)
a1.text(350, 17, "eje frenado", ha="center", fontsize=7)
a1.set_ylabel("ω (rad/s)")
a1.legend(fontsize=7, frameon=False, loc="upper right")
a2.set_ylabel("u (V)")
a2.set_xlabel("t (ms)")
fig.tight_layout()
salida = PNG / "26-antiwindup.png"
fig.savefig(salida, dpi=300)
print(salida)
