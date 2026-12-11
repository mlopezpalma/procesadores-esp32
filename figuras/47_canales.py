"""Figura 47-canales: canales IEEE 802.15.4 (11–26) frente a los WiFi 1, 6 y 11.

Centros: 2405 + 5·(k − 11) MHz para 802.15.4 (IEEE 802.15.4-2006, §6.1.2.1) y
2407 + 5·n MHz para WiFi. Anchos de la figura E.1 de la norma: 2 MHz para
802.15.4 y 22 MHz para 802.11b. Los canales que no pisa ningún WiFi salen de
python/zigbee/radio.py, el mismo código que usa cap47.py.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from zigbee import radio  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.4))
WIFI = (1, 6, 11)
libres = radio.libres(list(WIFI))
for n in WIFI:
    f = radio.centro_wifi(n)
    ax.add_patch(plt.Rectangle((f - 11, 0), 22, 1.0, fc="0.88", ec="black", lw=0.6))
    ax.text(f, 1.04, f"WiFi {n}", ha="center", va="bottom", fontsize=7.5)
for k in range(11, 27):
    f = radio.centro_15_4(k)
    libre = k in libres
    ax.add_patch(plt.Rectangle((f - 1, 0), 2, 0.55, fc="black" if libre else "0.55", ec="black", lw=0.4))
    ax.text(f, 0.58, str(k), ha="center", va="bottom", fontsize=7, weight="bold" if libre else "normal",
            rotation=90)
ax.axvspan(2400, 2483.5, color="0.96", zorder=-1)
ax.set_xlim(2395, 2490)
ax.set_ylim(0, 1.3)
ax.set_yticks([])
for lado in ("left", "right", "top"):
    ax.spines[lado].set_visible(False)
ax.set_xlabel("frecuencia (MHz)")
ax.set_title("Canales 802.15.4 de 2 MHz; en negro, los que no pisan los WiFi 1, 6 y 11",
             fontsize=7.5, loc="left")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "47-canales.png"
fig.savefig(salida, dpi=300)
print(salida)
