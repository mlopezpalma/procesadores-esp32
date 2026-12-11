"""Figura 63-histeresis: una sala que ronda los 30 °C (serie
sintética del capítulo, con 0,15 °C de ruido). Arriba, la medida, el
umbral de 30 °C y la vuelta en 28 °C. Abajo, los avisos: con un
umbral solo, uno por cada cruce hacia arriba; con histeresis, una
alerta y un fin.
"""
import sys

import matplotlib.pyplot as plt

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from nodered import filtros  # noqa: E402

serie = filtros.serie_sintetica(horas=24, media=29.0, ruido=0.15)
h = [i * 10 / 3600 for i in range(len(serie))]
cruces = [i + 1 for i, (a, b) in enumerate(zip(serie, serie[1:]))
          if a <= 30.0 < b]
avisos = filtros.histeresis(serie, 30.0, 28.0)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 2.9), sharex=True,
                             gridspec_kw={"height_ratios": [3, 1.3]})
a1.plot(h, serie, color="0.55", lw=0.5)
a1.axhline(30, color="black", lw=0.8, ls="--")
a1.axhline(28, color="black", lw=0.8, ls=":")
a1.text(0.2, 30.15, "ALTO = 30 °C", ha="left", fontsize=7)
a1.text(0.2, 27.6, "BAJO = 28 °C", ha="left", fontsize=7)
a1.set_ylabel("°C")
a1.grid(color="0.9", lw=0.5)
a2.vlines([h[i] for i in cruces], 1.1, 1.9, color="0.4", lw=0.5)
a2.vlines([h[i] for i, _ in avisos], 0.1, 0.9, color="black", lw=1.2)
a2.set_yticks([0.5, 1.5])
a2.set_yticklabels([f"histéresis: {len(avisos)}",
                    f"umbral solo: {len(cruces)}"], fontsize=7)
a2.set_ylim(0, 2)
a2.set_xlabel("hora del día (h)")
fig.tight_layout()
guardar(fig, "63-histeresis.png")
