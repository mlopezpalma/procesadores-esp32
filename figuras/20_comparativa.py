"""Figura 20-comparativa: precisión típica de temperatura y humedad.

Valores típicos de las hojas de datos (rango indicado en el capítulo):
DHT22 ±0,5 °C y ±2 %HR (Aosong AM2302); DS18B20 ±0,5 °C (−10…85 °C);
BME280 ±0,5 °C (0…65 °C) y ±3 %HR (BST-BME280-DS001 rev. 1.24);
BME680 ±0,5 °C a 25 °C y ±3 %HR (BST-BME680-DS001 rev. 1.9);
SHT31 ±0,2 °C y ±2 %HR (SHT3x-DIS v7); AHT20 ±0,3 °C y ±2 %HR (AHT20 V1.1);
SCD40 ±0,8 °C y ±6 %HR (SCD4x v1.7, 15–35 °C).
"""
import matplotlib.pyplot as plt

import tiempos

datos = [("DHT22", 0.5, 2), ("DS18B20", 0.5, None), ("BME280", 0.5, 3), ("BME680", 0.5, 3),
         ("SHT31", 0.2, 2), ("AHT20", 0.3, 2), ("SCD40", 0.8, 6)]
nombres = [d[0] for d in datos][::-1]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.3), sharey=True)
ys = range(len(datos))
a1.barh(ys, [d[1] for d in datos][::-1], color="0.45")
a2.barh(ys, [d[2] or 0 for d in datos][::-1], color="0.75", ec="black", lw=0.5)
for y, d in zip(ys, datos[::-1]):
    a1.text(d[1] + 0.02, y, f"±{d[1]:g}".replace(".", ","), va="center", fontsize=7)
    a2.text((d[2] or 0) + 0.1, y, f"±{d[2]:g}" if d[2] else "no mide", va="center", fontsize=7)
a1.set_yticks(list(ys))
a1.set_yticklabels(nombres)
a1.set_xlabel("temperatura, típica (°C)")
a2.set_xlabel("humedad, típica (%HR)")
a1.set_xlim(0, 1.0)
from matplotlib.ticker import FuncFormatter  # noqa: E402
a1.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
a2.set_xlim(0, 7.5)
for ax in (a1, a2):
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/20-comparativa.png", dpi=300)
