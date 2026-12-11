"""Figura 62-dpv: presión de vapor de saturación y déficit de presión
de vapor (DPV) frente a la temperatura, para tres humedades
relativas. Fórmula de Magnus con los coeficientes de Alduchov y
Eskridge (1996), la misma de python/ha/psicrometria.py y del
componente propio de ESPHome. La línea de 1,6 kPa es el umbral del
ejemplo del plano «Aviso por umbral», no un dato agronómico.
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from ha import psicrometria as P  # noqa: E402

t = np.linspace(0, 40, 200)
es = np.array([P.presion_saturacion_kpa(x) for x in t])
fig, ax = plt.subplots(figsize=(4.7, 2.4))
ax.plot(t, es, color="black", lw=1.4, label="es(T): saturación")
for hr, estilo in ((40, "--"), (60, "-."), (80, ":")):
    ax.plot(t, es * (1 - hr / 100), color="0.35", lw=1.0, ls=estilo,
            label=f"DPV con HR = {hr} %")
ax.axhline(1.6, color="0.6", lw=0.8)
ax.text(0.5, 1.7, "umbral del ejemplo", fontsize=7, color="0.3")
ax.plot([25], [P.deficit_kpa(25, 50)], "o", color="black", ms=3)
ax.annotate("25 °C, 50 %", xy=(25, P.deficit_kpa(25, 50)),
            xytext=(27, 0.6), fontsize=7,
            arrowprops=dict(arrowstyle="-", lw=0.6, color="black"))
ax.set_xlabel("Temperatura (°C)")
ax.set_ylabel("Presión (kPa)")
ax.set_xlim(0, 40)
ax.set_ylim(0, 7.5)
ax.legend(fontsize=7, frameon=False, loc="upper left")
guardar(fig, "62-dpv.png")
