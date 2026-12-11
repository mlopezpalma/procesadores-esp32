"""Figura 72 — Presupuesto de un ciclo de 5 min de la estación 73a (ESP32-C3, SCD41 y WiFi rápida).

Barras horizontales con la carga de cada partida en mA·s, calculadas con el mismo modelo que
calculos/cap73.py (python/estacion/presupuesto.py), de mayor a menor. Salida: png/72-presupuesto.png.
"""
import importlib.util
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
spec = importlib.util.spec_from_file_location("cap72", AQUI.parent / "calculos" / "cap73.py")
cap72 = importlib.util.module_from_spec(spec)
_salida = sys.stdout
sys.stdout = open("/dev/null", "w")          # cap72 imprime su JSON al cargarse
spec.loader.exec_module(cap72)
sys.stdout = _salida

q = cap72.ciclo().cargas()
pares = sorted(q.items(), key=lambda kv: kv[1])
tot = sum(q.values())
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.5))
for i, (k, v) in enumerate(pares):
    ax.barh(i, v, color="0.35" if v / tot > 0.05 else "0.7")
    ax.text(v + 2, i, f"{v:.1f} mA·s ({100 * v / tot:.1f} %)".replace(".", ","), va="center", fontsize=7)
ax.set_yticks(range(len(pares)))
ax.set_yticklabels([k for k, _ in pares])
ax.set_xlabel(f"carga por ciclo de 300 s (total {tot:.0f} mA·s)".replace(".", ","))
ax.set_xlim(0, 190)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(AQUI / "png" / "73-presupuesto.png", dpi=300)
print("png/72-presupuesto.png")
