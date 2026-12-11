"""Figura 68-cuantizacion: (a) la recta de cuantización afín
r = s·(q − z) de la entrada de la red de formas (s = 1/255, z = −128):
cada escalón es un valor int8; (b) histograma de los pesos int8 de la
segunda convolución: escala por canal, simétricos y con cero en 0.
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from tinyml import int8  # noqa: E402

MOD = tiempos.AQUI.parent / "python" / "tinyml" / "modelos"
red = int8.Red(MOD / "formas.npz")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.1))
r = np.linspace(-0.05, 1.05, 2000)
q = red.cuantizar(r).astype(int)
a1.plot(r, q, color="black", lw=0.8, drawstyle="steps-mid")
a1.axhline(red.cero_ent, color="0.6", lw=0.6, ls="--")
a1.text(0.3, red.cero_ent + 6, f"z = {red.cero_ent}  (r = 0)", fontsize=7)
a1.set_xlabel("valor real r (píxel / 255)")
a1.set_ylabel("q (int8)")
a1.set_title("(a) entrada: s = 1/255", fontsize=7.5)
ins = a1.inset_axes([0.62, 0.3, 0.34, 0.3])
zoom = (r > 0.30) & (r < 0.32)
ins.plot(r[zoom], q[zoom], color="black", lw=0.8, drawstyle="steps-mid")
ins.plot(r[zoom], r[zoom] / red.esc_ent + red.cero_ent, color="0.6", lw=0.6, ls="--")
ins.tick_params(labelsize=6)
ins.set_title("detalle", fontsize=6.5)
w = red.capas[2]["pesos"].ravel()
a2.hist(w, bins=np.arange(-128, 129, 8), color="0.6", ec="black", lw=0.4)
a2.set_xlabel("peso cuantizado (int8)")
a2.set_ylabel("cuántos")
a2.set_title("(b) pesos de la 2.ª convolución", fontsize=7.5)
fig.tight_layout()
guardar(fig, "68-cuantizacion.png")
