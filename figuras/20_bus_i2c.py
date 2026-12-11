"""Figura 20-bus-i2c: siete sensores en un bus I2C, con sus direcciones (proyecto 20h).

Direcciones de 7 bits de cada hoja de datos: AHT20 0x38, BH1750 0x23
(ADDR a GND), VEML7700 0x10, SHT31 0x44 (ADDR a GND), SCD40 0x62,
BME280 0x76 (SDO a GND) y BME680 0x77 (SDO a 3V3).
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import tiempos

fig, ax = plt.subplots(figsize=(4.7, 2.2))
ax.set_xlim(0, 51)
ax.set_ylim(0, 22)
ax.axis("off")
ax.add_patch(Rectangle((0.5, 6), 6, 10, fc="0.85", ec="black", lw=0.8))
ax.text(3.5, 11, "ESP32", ha="center", va="center", fontsize=7.5, weight="bold")
for y, txt in ((14, "SDA"), (12, "SCL")):
    ax.plot([6.5, 49], [y, y], color="black", lw=1.0 if txt == "SDA" else 0.8,
            ls="-" if txt == "SDA" else "--")
    ax.text(49.2, y, txt, fontsize=7, va="center")
ax.plot([8, 8], [14, 19], color="black", lw=0.6)
ax.plot([9.5, 9.5], [12, 19], color="black", lw=0.6)
ax.add_patch(Rectangle((7.6, 16.5), 0.8, 2, fc="white", ec="black", lw=0.6))
ax.add_patch(Rectangle((9.1, 16.5), 0.8, 2, fc="white", ec="black", lw=0.6))
ax.text(10.4, 18.6, "Rp equivalente\n(todas en paralelo) a 3V3", fontsize=7, va="center")
sensores = [("BME280", "0x76"), ("BME680", "0x77"), ("SHT31", "0x44"), ("AHT20", "0x38"),
            ("SCD40", "0x62"), ("BH1750", "0x23"), ("VEML\n7700", "0x10")]
for i, (n, d) in enumerate(sensores):
    x = 11 + i * 5.6
    ax.plot([x + 1.2, x + 1.2], [14, 9], color="black", lw=0.6)
    ax.plot([x + 2.6, x + 2.6], [12, 9], color="black", lw=0.6)
    ax.add_patch(Rectangle((x, 2.5), 5.0, 6.5, fc="white", ec="black", lw=0.8))
    ax.text(x + 2.5, 6.6, n, ha="center", fontsize=7)
    ax.text(x + 2.5, 4.2, d, ha="center", fontsize=7.5, weight="bold")
ax.text(27, 0.6, "una dirección distinta por sensor: comparten dos hilos sin conflicto",
        ha="center", fontsize=7)
fig.tight_layout(pad=0.2)
fig.savefig(tiempos.AQUI / "png/20-bus-i2c.png", dpi=300)
