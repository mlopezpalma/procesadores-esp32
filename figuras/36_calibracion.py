"""Figura 36.3 — Calibración afín con tres puntos.

Izquierda: una rejilla de píxeles de la pantalla vista en cuentas del panel (PanelSimulado: girado 1,5°,
escalas distintas en x e y, eje y invertido) y las tres cruces de calibración. Derecha: error en píxeles
en una diagonal de la pantalla sin calibrar (escala nominal 0–4095) y con la transformación de tres puntos.
Salida: png/36-calibracion.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from tactil import calibracion as cal  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
p = cal.PanelSimulado()
fig, (a, b) = plt.subplots(1, 2, figsize=(4.7, 2.3))
for xs in range(0, 321, 40):
    pts = np.array([p.crudo(xs, ys) for ys in range(0, 241, 10)])
    a.plot(pts[:, 0], pts[:, 1], color="0.6", lw=0.5)
for ys in range(0, 241, 40):
    pts = np.array([p.crudo(xs, ys) for xs in range(0, 321, 10)])
    a.plot(pts[:, 0], pts[:, 1], color="0.6", lw=0.5)
obj = cal.puntos_objetivo(320, 240)
cr = [p.crudo(*q) for q in obj]
for i, (x, y) in enumerate(cr, 1):
    a.plot(x, y, "k+", ms=8, mew=1.2)
    a.text(x + 80, y + 80, f"P{i}", fontsize=7)
a.set_xlim(0, 4095)
a.set_ylim(0, 4095)
a.set_xlabel("xr (cuentas)")
a.set_ylabel("yr (cuentas)")
a.set_title("Pantalla vista por el panel", fontsize=8)
k = cal.afin_tres_puntos(cr, obj)
t = np.linspace(0, 1, 50)
d = t * np.hypot(320, 240)
sin, con = [], []
for s in t:
    xs, ys = 320 * s, 240 * s
    xr, yr = p.crudo(xs, ys)
    sin.append(np.hypot(xr * 320 / 4096 - xs, yr * 240 / 4096 - ys))
    u, v = k.aplicar(xr, yr)
    con.append(np.hypot(u - xs, v - ys))
b.plot(d, sin, color="0.55", lw=1.2, label="sin calibrar")
b.plot(d, con, color="black", lw=1.2, label="tres puntos")
b.set_xlabel("posición en la diagonal (px)")
b.set_ylabel("error (px)")
b.legend(frameon=False, fontsize=7)
b.set_title("Error a lo largo de la diagonal", fontsize=8)
for ax in (a, b):
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "36-calibracion.png"
fig.savefig(salida, dpi=300)
print(salida)
