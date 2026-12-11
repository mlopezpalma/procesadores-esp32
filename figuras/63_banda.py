"""Figura 63-banda: tres horas de la serie sintética del capítulo
(una sala cada 10 s, redondeada a 0,1 °C) y los mensajes que deja
pasar el nodo filter en banda muerta de 0,2 °C
(nodered.filtros.banda_muerta, la misma regla que rbe.js).
"""
import sys

import matplotlib.pyplot as plt

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from nodered import filtros  # noqa: E402

serie = filtros.serie_sintetica(horas=24)[6 * 360:9 * 360]   # 6 h a 9 h
pasan = filtros.banda_muerta(serie, 0.2)
h = [6 + i * 10 / 3600 for i in range(len(serie))]
fig, ax = plt.subplots(figsize=(4.7, 2.2))
ax.plot(h, serie, color="0.65", lw=0.6, label="llega (cada 10 s)")
ax.step([h[i] for i in pasan], [serie[i] for i in pasan], where="post",
        color="black", lw=0.9, label="lo que ve la gráfica")
ax.plot([h[i] for i in pasan], [serie[i] for i in pasan], "o",
        color="black", ms=2.5, label=f"pasan: {len(pasan)} de {len(serie)}")
ax.set_xlabel("hora del día (h)")
ax.set_ylabel("temperatura (°C)")
ax.legend(fontsize=7, frameon=False, loc="lower left")
ax.grid(color="0.9", lw=0.5)
fig.tight_layout()
guardar(fig, "63-banda.png")
