"""Figura 38.3 — Carga gastada en cada ciclo de 10 min por la estación (ESP32-S3), con las dos estrategias de cap38.py.

A: el panel hiberna (1 µA, pierde la RAM) y cada despertar hace un refresco completo de 3 s.
B: el panel solo se apaga (20 µA, conserva la RAM): parcial de 0,3 s y un completo cada 6 despertares.
Se separa la carga despierto (arranque y medida + espera del refresco) de la carga dormido.
Salida: png/38-consumo.png.
"""
import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
r = json.loads(subprocess.run([sys.executable, "-I", str(AQUI.parent / "calculos" / "cap38.py")],
                              capture_output=True, text=True, check=True).stdout)


def num(s):
    return float(s.replace("≈", "").replace("mA·s", "").replace("µA", "").replace(" ", "").replace(",", "."))


plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 1.9))
for i, est in enumerate(("a", "b")):
    qa, qd = num(r[f"qact_{est}_s3"]), num(r[f"qdorm_{est}_s3"])
    ax.barh(i, qa, color="0.35")
    ax.barh(i, qd, left=qa, color="0.8")
    ax.text(qa + qd + 2, i, f"{qa + qd:.0f} mA·s → {r[f'dias_{est}_s3']}".replace(".", ","), va="center", fontsize=7)
ax.set_yticks([0, 1])
ax.set_yticklabels(["A: hiberna,\ncompleto siempre", "B: apaga, parcial\n+ completo cada 6"])
ax.barh(0, 0, color="0.35", label="despierto")
ax.barh(0, 0, color="0.8", label="dormido")
ax.legend(frameon=False, fontsize=7, loc="lower right")
ax.set_xlabel("carga por ciclo de 600 s (mA·s)")
ax.set_xlim(0, 175)
ax.invert_yaxis()
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(AQUI / "png" / "38-consumo.png", dpi=300)
print("png/38-consumo.png")
