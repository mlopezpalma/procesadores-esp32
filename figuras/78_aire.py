"""Figura 77-aire: tiempo en el aire acumulado en un día simulado (rastreador/simulacion.py).

El nodo sigue la ruta de ejemplo (sale de casa a las 8, vuelve a las 17) y el
planificador decide cada envío. Con SF7 sobra cuota; con SF9 y SF12 el cubo de fichas
(25 s/día, 5 s de reserva) frena los envíos y la curva se pega a la recta de la cuota.
La línea discontinua es el límite de TTN, 30 s en 24 h.
"""
from _mensajes import guardar  # noqa: F401
import matplotlib.pyplot as plt
import numpy as np

from lora.aire import tiempo_en_aire_sx126x
from rastreador import simulacion as S

fig, ax = plt.subplots(figsize=(4.7, 2.7))
for sf, estilo in ((7, "-"), (9, "--"), (12, ":")):
    toa = round(tiempo_en_aire_sx126x(24, sf, 125e3) * 1000)
    ev = S.simular(toa, 86_400)
    t = np.array([0] + [e["t"] for e in ev if e["envio"]]) / 3600
    aire = np.arange(len(t)) * toa / 1000
    ax.step(t, aire, where="post", color="black", ls=estilo, lw=1, label=f"SF{sf}")
ax.axhline(30, color="0.5", ls="-.", lw=0.8)
ax.text(0.3, 30.6, "cuota de TTN: 30 s", fontsize=7, color="0.3")
ax.axvspan(8, 9, color="0.9", lw=0)
ax.axvspan(17, 18, color="0.9", lw=0)
ax.text(8.5, 32.2, "ida", ha="center", fontsize=7)
ax.text(17.5, 32.2, "vuelta", ha="center", fontsize=7)
ax.set_xlim(0, 24)
ax.set_ylim(0, 35)
ax.set_xticks(range(0, 25, 4))
ax.set_xlabel("hora del día", fontsize=7)
ax.set_ylabel("aire acumulado (s)", fontsize=7)
ax.tick_params(labelsize=7)
ax.legend(fontsize=7, frameon=False, loc="center right")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "78-aire.png")
