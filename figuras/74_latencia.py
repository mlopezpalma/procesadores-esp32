"""Figura 73 — De la pulsación a la luz: el camino directo por el enlace frente al camino por el servidor.

Barras apiladas con los tiempos de calculos/cap74.py: despertar y reengancharse a la red (supuesto,
el mismo en los dos caminos), los saltos de radio (calculados con python/zigbee/radio.py) y el
software del servidor (supuesto). Salida: png/73-latencia.png.
"""
import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
r = json.loads(subprocess.run([sys.executable, "-I", str(AQUI.parent / "calculos" / "cap74.py")],
                              capture_output=True, text=True, check=True).stdout)


def num(s):
    return float(s.replace("≈", "").replace("ms", "").replace(" ", "").replace(",", "."))


red, salto, soft = num(r["h_red_ms"]), num(r["salto_ms"]), num(r["h_soft"])
caminos = [("enlace directo\n(1 salto)", [red, salto, 0]),
           ("por el servidor\n(3 saltos)", [red, 3 * salto, soft])]
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 1.8))
grises = ["0.8", "0.2", "0.55"]
nombres = ["despertar y red (supuesto)", "radio", "software del servidor (supuesto)"]
for i, (nom, partes) in enumerate(caminos):
    izq = 0
    for p, g, n in zip(partes, grises, nombres):
        ax.barh(i, p, left=izq, color=g, label=n if i == 1 else None)
        izq += p
    ax.text(izq + 15, i, f"{izq:.0f} ms".replace(".", ","), va="center", fontsize=7)
ax.set_yticks([0, 1])
ax.set_yticklabels([c[0] for c in caminos])
ax.set_xlabel("tiempo desde la pulsación (ms)")
ax.set_xlim(0, 1300)
ax.invert_yaxis()
ax.legend(frameon=False, fontsize=6.5, loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=3)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(AQUI / "png" / "74-latencia.png", dpi=300)
print("png/73-latencia.png")
