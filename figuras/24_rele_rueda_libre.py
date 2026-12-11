"""Figura 24.1 — Bobina del relé al apagar el transistor: sin diodo, con diodo y con diodo + zéner.

Bobina Songle SRD-05VDC-SL-C (70 Ω a 5 V, hoja de datos) con L = 0,1 H (HIPÓTESIS: la hoja no la da) y una capacidad
parásita supuesta de 100 pF en el colector. Diodo con VF = 0,8 V (hipótesis) y zéner de 24 V.
Integración numérica de L·di/dt = 5 − R·i − v. Salida: png/24-rele-rueda-libre.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
V, R, L, C, VF, VZ = 5.0, 70.0, 0.1, 100e-12, 0.8, 24.0
I0 = V / R

# a) Sin diodo: circuito RLC serie, el condensador parásito en el colector parte de 0 V.
dt = 1e-9
t = np.arange(0, 6e-6, dt)   # primer cuarto de la oscilación: hasta el pico
i, vc = I0, 0.0
vce = np.empty_like(t)
for k in range(len(t)):
    vce[k] = vc
    di = (V - R * i - vc) / L
    i += di * dt
    vc += i / C * dt

# b) y c) Con diodo y con diodo + zéner: L·di/dt = −(R·i + Vextra) mientras i > 0.
tm = np.linspace(0, 4e-3, 2000)
tau = L / R


def caida(vextra):
    i0 = vextra / R
    i = (I0 + i0) * np.exp(-tm / tau) - i0
    return np.clip(i, 0, None)


i_d, i_z = caida(VF), caida(VF + VZ)
v_d = np.where(i_d > 0, V + VF, V)
v_z = np.where(i_z > 0, V + VF + VZ, V)

fig, ejes = plt.subplots(3, 1, figsize=(4.7, 4.6))
ax = ejes[0]
ax.plot(t * 1e6, vce, color="black", lw=0.8)
ax.axhline(40, color="0.5", ls="--", lw=0.8)
ax.text(2.6, 250, "línea discontinua: VCEO del 2N2222A (40 V);\nel transistor entra en ruptura mucho antes", fontsize=7)
ax.set_xlabel("Tiempo (µs)")
ax.set_ylabel("VCE sin diodo (V)")
ax.set_title("a) Sin diodo: la tensión sube hasta unos 2,3 kV en 5 µs (LC ideal)", fontsize=7.5, loc="left")
ax = ejes[1]
ax.plot(tm * 1e3, i_d * 1e3, color="black", lw=1.0, label="con diodo")
ax.plot(tm * 1e3, i_z * 1e3, color="0.45", lw=1.0, ls="--", label="diodo + zéner de 24 V")
ax.axhline(0.1 * I0 * 1e3, color="0.6", lw=0.7, ls=":")
ax.text(2.2, 0.1 * I0 * 1e3 + 3, "liberación, como muy tarde", fontsize=7)
ax.set_ylabel("Corriente (mA)")
ax.set_title("b) Corriente de la bobina tras el apagado", fontsize=7.5, loc="left")
ax.legend(frameon=False, fontsize=7)
ax = ejes[2]
ax.plot(tm * 1e3, v_d, color="black", lw=1.0, label="con diodo")
ax.plot(tm * 1e3, v_z, color="0.45", lw=1.0, ls="--", label="diodo + zéner")
ax.set_xlabel("Tiempo desde el apagado (ms)")
ax.set_ylabel("VCE (V)")
ax.set_title("c) Tensión en el colector", fontsize=7.5, loc="left")
ax.legend(frameon=False, fontsize=7)
coma = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
for ax in ejes:
    ax.xaxis.set_major_formatter(coma)
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "24-rele-rueda-libre.png"
fig.savefig(salida, dpi=300)
print(salida)
