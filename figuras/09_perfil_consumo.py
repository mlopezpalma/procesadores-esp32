"""Figura 9.3 — Perfil de corriente de un nodo que duerme y despierta cada 10 min (escala logarítmica).

Mismas hipótesis que repo/calculos/cap09.py: arranque y medida 0,25 s a 30 mA; WiFi 1,5 s a 100 mA; dormido
5 µA (deep sleep del ESP32-C3, variantes.json) + 5 µA del regulador. Es un modelo, no una medida.
Salida: png/09-perfil-consumo.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
FASES = [(0.25, 30.0), (1.5, 100.0)]
I_DORMIDO = 0.010           # mA
PERIODO = 600.0             # s
t, i = [0.0], [I_DORMIDO]
inicio = 20.0
for k in range(3):          # tres ciclos
    t0 = inicio + k * PERIODO
    t += [t0]
    i += [I_DORMIDO]
    for d, c in FASES:
        t += [t0, t0 + d]
        i += [c, c]
        t0 += d
    t += [t0]
    i += [I_DORMIDO]
t += [2 * PERIODO + 100]
i += [I_DORMIDO]
fig, ax = plt.subplots(figsize=(4.7, 2.4))
ax.plot(t, i, color="black", lw=0.9, drawstyle="default")
ax.set_yscale("log")
ax.set_ylim(0.005, 300)
ax.set_xlim(0, 2 * PERIODO + 100)
ax.set_xlabel("Tiempo (s)")
ax.set_ylabel("Corriente (mA)")
ax.annotate("despierto 1,75 s:\n30 mA y luego 100 mA", xy=(inicio + 1, 100), xytext=(120, 40), fontsize=7,
            arrowprops=dict(arrowstyle="-", lw=0.5))
ax.text(300, 0.014, "dormido ≈ 598 s a 10 µA", fontsize=7, ha="center")
ax.annotate("", xy=(inicio, 0.5), xytext=(inicio + PERIODO, 0.5), arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(inicio + PERIODO / 2, 0.65, "periodo 600 s", ha="center", fontsize=7)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "09-perfil-consumo.png"
fig.savefig(salida, dpi=300)
print(salida)
