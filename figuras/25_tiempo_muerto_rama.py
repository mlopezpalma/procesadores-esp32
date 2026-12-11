"""Figura 25.3 — Una rama de puente discreto durante el tiempo muerto, con la corriente saliendo hacia el motor.

Señales de puerta HIN y LIN, tensión del punto medio y por dónde pasa la corriente. Bus de 12 V (hipótesis),
diodo con 0,7 V (hipótesis), periodo de 50 µs (20 kHz), ciclo del 40 % y tiempo muerto exagerado a 3 µs
(el proyecto 25b usa 1 µs). Salida: png/25-tiempo-muerto-rama.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
T, D, tm, V, VD = 50.0, 0.4, 3.0, 12.0, 0.7
t = np.linspace(0, T, 4001)
hin = ((t >= tm) & (t < D * T)).astype(float)
lin = ((t >= D * T + tm) & (t < T)).astype(float)
# Corriente positiva (sale de la rama): con HIN el nodo vale V; si no, conduce el MOSFET bajo
# (0 V) o, durante el tiempo muerto, el diodo del bajo (−0,7 V).
vsw = np.where(hin > 0, V, np.where(lin > 0, 0.0, -VD))
fig, ejes = plt.subplots(4, 1, figsize=(4.7, 3.6), sharex=True,
                         gridspec_kw={"height_ratios": [1, 1, 1.6, 0.9]})
for ax, y, nombre in zip(ejes[:2], (hin, lin), ("HIN (alto)", "LIN (bajo)")):
    ax.plot(t, y, color="black", lw=0.9, drawstyle="steps-post")
    ax.set_ylim(-0.2, 1.4)
    ax.set_yticks([0, 1])
    ax.set_ylabel(nombre, rotation=0, ha="right", va="center")
ejes[2].plot(t, vsw, color="black", lw=0.9, drawstyle="steps-post")
ejes[2].set_ylabel("V punto\nmedio (V)", rotation=0, ha="right", va="center")
ejes[2].set_yticks([0, V])
ejes[2].set_yticklabels(["0", "12"])
ejes[2].annotate("−0,7 V (diodo)", xy=(D * T + tm / 2, -VD), xytext=(D * T + 6, 3.0), fontsize=7,
                 arrowprops=dict(arrowstyle="->", lw=0.6))
ejes[2].axhline(D * V, color="0.5", ls="--", lw=0.7)
ejes[2].text(T * 0.62, D * V + 0.6, "media deseada D·V", fontsize=7, color="0.3")
# Quién conduce
ejes[3].set_ylim(0, 1)
ejes[3].set_yticks([])
ejes[3].set_ylabel("conduce", rotation=0, ha="right", va="center")
tramos = [(0, tm, "diodo\nbajo"), (tm, D * T, "MOSFET alto"), (D * T, D * T + tm, "diodo\nbajo"),
          (D * T + tm, T, "MOSFET bajo")]
for a, b, txt in tramos:
    ejes[3].text((a + b) / 2, 0.45, txt, ha="center", va="center", fontsize=7)
    ejes[3].axvline(b, color="0.6", lw=0.5)
for ax in ejes:
    ax.spines[["top", "right"]].set_visible(False)
    for x0 in (0, D * T):
        ax.axvspan(x0, x0 + tm, color="0.85", lw=0)
ejes[3].set_xlabel("Tiempo (µs) — bandas grises: tiempo muerto (dibujado de 3 µs)")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "25-tiempo-muerto-rama.png"
fig.savefig(salida, dpi=300)
print(salida)
