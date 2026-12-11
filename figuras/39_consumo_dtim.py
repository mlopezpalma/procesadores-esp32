"""Figura 39-consumo-dtim: corriente de una estación WiFi dormida.

Arriba, perfil del modelo del capítulo (C6): 35 µA dormida y 78 mA
durante 1,5 ms en cada baliza DTIM (hipótesis), con DTIM 1 y DTIM 3.
Abajo, corriente media del modelo frente a la medida por Espressif
(ESP-IDF v5.5, «Low Power Mode in Wi-Fi Scenarios», caja apantallada).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.6),
                             gridspec_kw={"height_ratios": [1, 1.1]})
B, TD, IS, IRX = 102.4, 1.5, 0.035, 78.0
for dtim, y0, txt in ((1, 1.2, "DTIM 1"), (3, 0.0, "DTIM 3")):
    xs, ys = [0], [y0]
    t = 0.0
    while t < 650:
        xs += [t, t, t + TD, t + TD]
        ys += [y0, y0 + 1, y0 + 1, y0]
        t += dtim * B
    a1.plot(xs, ys, color="black", lw=0.8)
    a1.text(-8, y0 + 0.4, txt, ha="right", va="center", fontsize=7)
a1.set_xlim(-60, 650)
a1.set_ylim(-0.2, 2.4)
a1.set_yticks([])
a1.set_xlabel("tiempo (ms): picos de 78 mA y 1,5 ms; dormida, 35 µA")
for lado in ("left", "right", "top"):
    a1.spines[lado].set_visible(False)
dt = [1, 3, 10]
modelo = [IS + (IRX - IS) * TD / (d * B) for d in dt]
medido = [0.919, 0.368, 0.172]
x = range(len(dt))
a2.bar([i - 0.18 for i in x], modelo, 0.36, color="white", ec="black",
       label="modelo (hipótesis)")
a2.bar([i + 0.18 for i in x], medido, 0.36, color="0.6", ec="black",
       label="Espressif, ESP32-C6")
a2.set_xticks(list(x), [f"DTIM {d}" for d in dt])
a2.set_ylabel("corriente media (mA)")
a2.yaxis.set_major_formatter(
    plt.FuncFormatter(lambda v, _: f"{v:.2f}".replace(".", ",")))
a2.legend(fontsize=7, frameon=False)
for lado in ("right", "top"):
    a2.spines[lado].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "39-consumo-dtim.png"
fig.savefig(salida, dpi=300)
print(salida)
