"""Figura 71-ciclo: el ciclo de trabajo con la IA del capítulo 72.
Pedir con contexto → compilar → leer → probar → corregir, con la
salida que alimenta el paso siguiente en cada flecha.
"""
import math

import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, guardar, limpiar

fig, ax = plt.subplots(figsize=(4.7, 3.2))
pasos = ["1. Pedir\ncon contexto", "2. Compilar todos\nlos entornos",
         "3. Leer\ncontra la lista", "4. Probar\n(pytest y placa)",
         "5. Corregir\no volver a pedir"]
flechas = ["código", "0 errores", "sin hallazgos", "falla algo",
           "error exacto\ny contexto"]
cx, cy, R = 2.35, 1.55, 1.25
pos = []
for i, p in enumerate(pasos):
    a = math.pi / 2 - i * 2 * math.pi / len(pasos)
    x, y = cx + R * 1.45 * math.cos(a), cy + R * math.sin(a)
    pos.append((x, y))
    caja(ax, x - 0.6, y - 0.22, 1.2, 0.44, p,
         relleno=GRIS_CLARO if i in (1, 3) else "white", tam=6.8)
for i in range(len(pasos)):
    (x0, y0), (x1, y1) = pos[i], pos[(i + 1) % len(pasos)]
    ax.annotate("", xy=(x1 + (x0 - x1) * 0.28, y1 + (y0 - y1) * 0.35),
                xytext=(x0 + (x1 - x0) * 0.28, y0 + (y1 - y0) * 0.35),
                arrowprops=dict(arrowstyle="-|>", lw=0.8, color="black",
                                connectionstyle="arc3,rad=-0.2"))
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    ax.text(cx + (xm - cx) * 1.28, cy + (ym - cy) * 1.32, flechas[i],
            ha="center", va="center", fontsize=6.5, style="italic")
ax.text(cx, cy, "hasta que\ncompila, se lee\ny funciona\nen placa",
        ha="center", va="center", fontsize=7)
ax.set_xlim(-0.1, 4.8)
ax.set_ylim(-0.05, 3.15)
limpiar(ax)
guardar(fig, "72-ciclo.png")
