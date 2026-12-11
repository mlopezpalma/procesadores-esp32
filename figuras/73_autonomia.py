"""Figura 72 — Autonomía de la estación con una celda 18650 frente al periodo de despertar.

Cuatro curvas: SCD40 en medida periódica de bajo consumo, SCD41 con un disparo único por despertar (con la
carga por disparo de la hoja de datos) y sin sensor de CO₂, con WiFi rápida;
y SCD41 con la WiFi normal. Línea de puntos: el requisito de 100 días. Modelo y supuestos de
calculos/cap73.py. Salida: png/72-autonomia.png.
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
sys.stdout = open("/dev/null", "w")
spec.loader.exec_module(cap72)
sys.stdout = _salida
from estacion.presupuesto import autonomia_h  # noqa: E402

periodos = list(range(60, 1801, 30))
curvas = [("SCD40 bajo consumo", "scd40lp", "rapida", "0.6", "-."),
          ("SCD41, WiFi normal", "scd41", "normal", "0.5", "--"),
          ("SCD41, WiFi rápida", "scd41", "rapida", "0.0", "-"),
          ("sin CO₂, WiFi rápida", "no", "rapida", "0.3", ":")]
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.6))
for nombre, co2, wifi, gris, estilo in curvas:
    d = [autonomia_h(cap72.ciclo(co2=co2, wifi=wifi, periodo=t).corriente_media_ma(),
                     cap72.PILA18650, cap72.UTIL, cap72.AUTO) / 24 for t in periodos]
    ax.plot([t / 60 for t in periodos], d, estilo, color=gris, lw=1.3, label=nombre)
ax.axhline(cap72.REQ_DIAS, color="0.4", lw=0.8, ls=":")
ax.text(29.5, cap72.REQ_DIAS + 8, "requisito", ha="right", fontsize=7)
ax.axvline(5, color="0.75", lw=0.8)
ax.text(5.3, 20, "5 min", fontsize=7)
ax.set_xlabel("periodo entre despertares (min)")
ax.set_ylabel("autonomía (días)")
ax.set_xlim(1, 30)
ax.set_ylim(0, None)
ax.legend(frameon=False, fontsize=7, loc="upper left")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(AQUI / "png" / "73-autonomia.png", dpi=300)
print("png/72-autonomia.png")
