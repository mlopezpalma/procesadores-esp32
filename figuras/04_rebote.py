"""Figura 4.1 — Rebote de un pulsador y la misma señal tras el filtro RC.

Simulación (no medida): el contacto se cierra en t = 1 ms con rebotes de duración y separación crecientes
(hipótesis de forma típica). Filtro RC de cap04.py: al pulsar, tau = R2·C = 10 ms. Umbrales 0,25·VDD y 0,75·VDD
(hoja de datos del ESP32 v5.3). Salida: png/04-rebote.png, en grises, 300 ppp y 4,7 in de ancho.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
VDD = 3.3
dt = 1e-6
t = np.arange(0, 40e-3, dt)
# contacto: 1 = cerrado. Rebotes entre 1 y 4 ms.
cerrado = np.zeros_like(t, dtype=bool)
tramos = [(1.0, 1.15), (1.35, 1.6), (1.9, 2.3), (2.6, 3.2), (3.5, 40)]
for a, b in tramos:
    cerrado |= (t >= a * 1e-3) & (t < b * 1e-3)
v_bruta = np.where(cerrado, 0.0, VDD)
# RC: carga por R1+R2 (20 ms) si abierto, descarga por R2 (10 ms) si cerrado
v = np.empty_like(t)
v[0] = VDD
for i in range(1, len(t)):
    if cerrado[i]:
        v[i] = v[i - 1] + (0 - v[i - 1]) * dt / 10e-3
    else:
        v[i] = v[i - 1] + (VDD - v[i - 1]) * dt / 20e-3

fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.3), sharex=True)
ms = t * 1e3
a1.plot(ms, v_bruta, color="black", lw=0.9)
a1.set_ylabel("Pin sin filtro (V)")
a1.set_ylim(-0.3, 3.7)
a1.annotate("rebotes: 5 flancos de bajada", xy=(2.0, 1.6), xytext=(8, 1.6), fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.6))
a2.plot(ms, v, color="black", lw=0.9, label="pin con RC")
a2.axhline(0.75 * VDD, color="0.45", ls="--", lw=0.7)
a2.axhline(0.25 * VDD, color="0.45", ls=":", lw=0.8)
a2.text(39.5, 0.75 * VDD + 0.1, r"$V_\mathrm{IH}$ mín. = 0,75·VDD", ha="right", fontsize=7, color="0.3")
a2.text(39.5, 0.25 * VDD + 0.1, r"$V_\mathrm{IL}$ máx. = 0,25·VDD", ha="right", fontsize=7, color="0.3")
cruce = ms[np.argmax(v < 0.25 * VDD)]
a2.axvline(cruce, color="0.6", lw=0.6)
a2.text(cruce + 0.5, 1.25, f"un solo cruce\na {cruce:.1f} ms".replace(".", ","), fontsize=7)
a2.set_ylabel("Pin con RC (V)")
a2.set_xlabel("Tiempo (ms)")
a2.set_ylim(-0.3, 3.7)
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "04-rebote.png"
fig.savefig(salida, dpi=300)
print(salida)
