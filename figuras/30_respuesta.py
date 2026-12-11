"""Figura 30.3 — El robot de equilibrio simulado con el modelo NO lineal.

Columna izquierda: recuperación desde 5° con la cascada del libro (negro) y con el LQR (gris):
inclinación, posición y tensión. Columna derecha: con la cascada, empujón de 0,3 N·s al segundo 1
(línea continua) y orden de ir a 0,3 m/s (discontinua): para acelerar hacia delante, las ruedas
retroceden primero un poco y el cuerpo se inclina hacia delante.
Salida: png/30-respuesta.png.
"""
import numpy as np

from _robot_comun import comas, guardar, limpiar, plt
from robot.pendulo import Cascada, Lqr, ganancia_lqr, simular


def casc():
    return Cascada(80, 10, 0.8, 0.8)


fig, ejes = plt.subplots(3, 2, figsize=(4.7, 4.2), sharex="col")
for ctrl, col in ((casc(), "black"), (Lqr(ganancia_lqr()), "0.55")):
    d = simular(ctrl, 2.5, th0_grados=5.0)
    ejes[0, 0].plot(d["t"], np.degrees(d["th"]), color=col, lw=1.0)
    ejes[1, 0].plot(d["t"], d["x"] * 100, color=col, lw=1.0)
    ejes[2, 0].plot(d["t"], d["u"], color=col, lw=0.8)
ejes[0, 0].set_ylabel("θ (°)")
ejes[1, 0].set_ylabel("x (cm)")
ejes[2, 0].set_ylabel("u (V)")
ejes[2, 0].set_xlabel("t (s)")
ejes[0, 0].legend(["cascada", "LQR"], fontsize=7, frameon=False)
d1 = simular(casc(), 4.0, th0_grados=0.0, empujon=(1.0, 0.1, 3.0))
d2 = simular(casc(), 4.0, th0_grados=0.0, v_ref=lambda t: 0.3 if t > 1 else 0.0)
for d, est in ((d1, "-"), (d2, "--")):
    ejes[0, 1].plot(d["t"], np.degrees(d["th"]), color="black", ls=est, lw=1.0)
    ejes[1, 1].plot(d["t"], d["v"], color="black", ls=est, lw=1.0)
    ejes[2, 1].plot(d["t"], d["u"], color="black", ls=est, lw=0.8)
ejes[0, 1].legend(["empujón", "v pedida 0,3 m/s"], fontsize=7, frameon=False)
ejes[1, 1].set_ylabel("v (m/s)")
ejes[2, 1].set_xlabel("t (s)")
for ax in ejes.ravel():
    limpiar(ax)
comas(*ejes.ravel())
fig.tight_layout()
guardar(fig, "30-respuesta.png")
