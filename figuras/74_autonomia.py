"""Figura 73 — Autonomía de los aparatos con pila (ESP32-H2, LiPo de 1000 mAh, supuestos de cap74.py).

Izquierda: el sensor 74a frente a su periodo de informe, con la pull-up del reed de 1 MΩ y de 100 kΩ.
Derecha: el interruptor 74c frente a las pulsaciones al día. Salida: png/73-autonomia.png.
"""
import importlib.util
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
spec = importlib.util.spec_from_file_location("cap73", AQUI.parent / "calculos" / "cap74.py")
cap73 = importlib.util.module_from_spec(spec)
_salida = sys.stdout
sys.stdout = open("/dev/null", "w")
spec.loader.exec_module(cap73)
sys.stdout = _salida
from estacion.presupuesto import autonomia_h  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a, b) = plt.subplots(1, 2, figsize=(4.7, 2.2))
per = range(60, 3601, 60)
for r_, est, nom in ((1e6, "-", "pull-up 1 MΩ"), (1e5, "--", "pull-up 100 kΩ")):
    a.plot([p / 60 for p in per],
           [autonomia_h(cap73.sensor(r_, p), cap73.CAP, cap73.UTIL, cap73.AUTO) / 24 for p in per],
           est, color="0.1", lw=1.2, label=nom)
a.axvline(5, color="0.7", lw=0.8)
a.set_xlabel("periodo del sensor (min)")
a.set_ylabel("autonomía (días)")
a.legend(frameon=False, fontsize=6.5)
pul = range(1, 201)
b.plot(list(pul), [autonomia_h(cap73.interruptor(p), cap73.CAP, cap73.UTIL, cap73.AUTO) / 24
                   for p in pul], color="0.1", lw=1.2)
b.axvline(20, color="0.7", lw=0.8)
b.set_xlabel("pulsaciones al día")
b.set_ylim(0, None)
for ax in (a, b):
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_ylim(0, None)
fig.tight_layout()
fig.savefig(AQUI / "png" / "74-autonomia.png", dpi=300)
print("png/73-autonomia.png")
