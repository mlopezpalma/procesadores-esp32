"""Figura 29.4 — Seguidor de línea.

Arriba: lecturas de los cinco sensores (calibradas, 0 blanco y 1 negro) y posición estimada por el
centroide frente a la posición real de la línea; fuera de ±30 mm la estimación se satura.
Abajo: error lateral de la línea con v = 0,3 m/s saliendo 2 cm desplazado, con kp crítico
(4·v/d² ≈ 333) y con la cuarta parte y el cuádruple.
Salida: png/29-seguidor.png.
"""
import numpy as np

from _robot_comun import comas, guardar, limpiar, plt
from robot.seguidor import ControlLinea, Regleta, kp_critico, simular_seguidor

reg = Regleta()
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.6))
e = np.linspace(-0.045, 0.045, 400)
pos = reg.posiciones()
lect = np.array([reg.lectura(np.abs(pos - x)) for x in e])
for k in range(reg.n):
    a1.plot(e * 1e3, lect[:, k], color="0.6", lw=0.8)
est = [reg.estimar(l) for l in lect]
est = np.array([np.nan if v is None else v for v in est])
a1b = a1.twinx()
a1b.plot(e * 1e3, est * 1e3, color="black", lw=1.2, label="estimada")
a1b.plot(e * 1e3, e * 1e3, color="black", lw=0.6, ls="--", label="real")
a1.set_xlabel("posición de la línea respecto a la regleta (mm)")
a1.set_ylabel("lectura (0–1)", color="0.4")
a1b.set_ylabel("posición estimada (mm)")
a1b.legend(fontsize=7, frameon=False, loc="upper left")
v = 0.3
kc = kp_critico(v, reg.adelanto)
for f, est_l, nom in ((0.25, ":", "kp/4"), (1.0, "-", "kp crítico"), (4.0, "--", "4·kp")):
    d = simular_seguidor(ControlLinea(kc * f), v, 1.5, pose0=(0, 0.02, 0))
    a2.plot(d["t"], d["e_real"] * 1e3, color="black" if f == 1 else "0.5", ls=est_l, lw=1.0, label=nom)
a2.axhline(0, color="0.7", lw=0.5)
a2.set_xlabel("t (s)")
a2.set_ylabel("error lateral (mm)")
a2.legend(fontsize=7, frameon=False)
limpiar(a2)
comas(a1, a1b, a2)
fig.tight_layout()
guardar(fig, "29-seguidor.png")
