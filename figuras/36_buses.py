"""Figura 36.5 — Fotogramas por segundo de pantalla completa según el bus (cota ideal, sin órdenes ni huecos).

Calculado con python/tactil/buses.py y los datos de cap36.py: SPI a 10 MHz (límite del ILI9341) y a 40 MHz
(CYD y CoreS3), i80 de 8 bits a 15 MHz (T-Display S3, 170 × 320) y RGB de 16 bits a 16 MHz (Waveshare 4,3",
800 × 480, que barre la pantalla siempre).
Salida: png/36-buses.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from tactil import buses  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
datos = [("SPI 10 MHz\n320 × 240", buses.fps_spi(320, 240, 10e6)),
         ("SPI 40 MHz\n320 × 240", buses.fps_spi(320, 240, 40e6)),
         ("i80 8 bits 15 MHz\n170 × 320", buses.fps_i80(170, 320, 15e6)),
         ("RGB 16 bits 16 MHz\n800 × 480", buses.fps_rgb(800, 480, 16e6, 4, 8, 8, 4, 8, 8))]
fig, ax = plt.subplots(figsize=(4.7, 2.3))
y = range(len(datos))
ax.barh(list(y), [d[1] for d in datos], color=["0.75", "0.55", "0.35", "0.15"])
ax.set_yticks(list(y))
ax.set_yticklabels([d[0] for d in datos], fontsize=7)
for i, (_, v) in enumerate(datos):
    ax.text(v + 2, i, f"{v:.1f}".replace(".", ","), va="center", fontsize=7)
ax.set_xlabel("fotogramas por segundo (pantalla completa, ideal)")
ax.invert_yaxis()
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "36-buses.png"
fig.savefig(salida, dpi=300)
print(salida)
