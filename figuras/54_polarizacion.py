"""Figura 54-polarizacion: tensión diferencial A-B del bus RS-485 en
reposo según las resistencias de polarización (pull-up en A y
pull-down en B, del mismo valor), calculada con el divisor
Vcc · Rcarga / (2 Rpol + Rcarga).

Carga: dos terminaciones de 120 Ω en paralelo (60 Ω), con y sin 32
cargas unitarias (12 kΩ por línea, ≈ 750 Ω diferenciales). La franja
gris es el intervalo de 450-650 Ω de MODBUS over Serial Line V1.02
(3.4.6); la línea de trazos, el umbral de ±200 mV del receptor
(hoja de datos del MAX3485).
"""
import numpy as np
import matplotlib.pyplot as plt

from tiempos import GRIS_CLARO  # noqa: F401  (estilo común)

R = np.linspace(200, 1200, 400)
RT = 60.0
RUL = 24e3 / 32
RT32 = 1 / (1 / RT + 1 / RUL)

fig, ax = plt.subplots(figsize=(4.7, 2.7))
ax.axvspan(450, 650, color="0.88", lw=0)
ax.text(550, 470, "450-650 Ω\n(norma)", ha="center", fontsize=7)
estilos = {(5.0, RT): ("-", "5 V, 60 Ω"),
           (5.0, RT32): (":", "5 V, 60 Ω y 32 cargas"),
           (3.3, RT): ("-", "3,3 V, 60 Ω"),
           (3.3, RT32): ("--", "3,3 V, 60 Ω y 32 cargas")}
for (vcc, rc), (est, txt) in estilos.items():
    v = vcc * rc / (2 * R + rc) * 1e3
    color = "black" if vcc == 5.0 else "0.5"
    ax.plot(R, v, ls=est, color=color, lw=1.1, label=txt)
ax.axhline(200, color="black", lw=0.7, ls=(0, (4, 3)))
ax.text(1190, 207, "umbral del receptor: 200 mV", ha="right",
        va="bottom", fontsize=7)
ax.set_xlabel("Rpol de cada resistencia (Ω)")
ax.set_ylabel("V(A) − V(B) en reposo (mV)")
ax.set_xlim(200, 1200)
ax.set_ylim(0, 560)
ax.legend(fontsize=7, frameon=False, loc="upper right")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig("png/54-polarizacion.png", dpi=300)
