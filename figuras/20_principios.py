"""Figura 20-principios: cuatro principios de medida de los sensores ambientales.

Esquemas (no a escala):
a) humedad capacitiva: polímero entre dos electrodos; el agua absorbida
   sube la permitividad y la capacidad (DHT22, SHT31, AHT20, BME280);
b) CO₂ fotoacústico NDIR (SCD40): luz infrarroja pulsada a 4,26 µm, el
   CO₂ la absorbe, se calienta y la presión oscila: lo oye un micrófono;
c) partículas por dispersión láser (PMS5003): un ventilador mueve el aire
   y cada partícula desvía luz hacia un fotodiodo;
d) gas de óxido metálico (BME680, MQ-135): capa calentada cuya
   resistencia baja con los gases reductores.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

import tiempos

fig, axs = plt.subplots(2, 2, figsize=(4.7, 3.5))
for ax in axs.flat:
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7)
    ax.set_aspect("equal")
    ax.axis("off")
G1, G2, G3 = "0.85", "0.6", "0.35"


def flecha(ax, a, b, **kw):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=7,
                                 color=kw.pop("color", "black"), lw=0.8, **kw))


# a) Humedad capacitiva
ax = axs[0, 0]
ax.set_title("a) Humedad: condensador", fontsize=7.5)
ax.add_patch(Rectangle((1, 1), 8, 0.6, color="black"))
ax.add_patch(Rectangle((1, 1.6), 8, 2.0, color=G1, ec="black", lw=0.6))
ax.add_patch(Rectangle((1, 3.6), 8, 0.4, fc="white", ec="black", lw=0.8, hatch="////"))
for x, y in ((2, 2.4), (3.6, 3.0), (5.2, 2.2), (6.8, 2.8), (8.0, 2.0), (4.4, 5.0), (7.2, 5.4)):
    ax.add_patch(Circle((x, y), 0.22, color=G3))
flecha(ax, (4.4, 4.7), (4.4, 3.95))
flecha(ax, (7.2, 5.1), (7.2, 3.95))
ax.text(5, 0.35, "electrodo inferior", ha="center", fontsize=7)
ax.text(5, 6.2, "electrodo poroso", ha="center", fontsize=7)
ax.text(5, 2.6, "polímero: ε sube con el agua", ha="center", fontsize=7, va="center", bbox=dict(fc="white", ec="none", pad=0.6))

# b) CO₂ fotoacústico
ax = axs[0, 1]
ax.set_title("b) CO₂: NDIR fotoacústico", fontsize=7.5)
ax.add_patch(Rectangle((0.6, 1.2), 8.8, 4.4, fc="white", ec="black", lw=0.8))
ax.add_patch(Rectangle((1.0, 2.6), 1.0, 1.6, color=G3))
ax.text(1.5, 4.5, "IR", ha="center", fontsize=7)
ax.add_patch(Rectangle((2.6, 2.4), 0.35, 2.0, fc=G2, ec="black", lw=0.5))
ax.text(2.8, 0.55, "filtro 4,26 µm", ha="center", fontsize=7)
for x, y in ((4.4, 3.0), (5.4, 4.0), (6.3, 2.7), (7.1, 3.7)):
    ax.add_patch(Circle((x, y), 0.25, color=G2, ec="black", lw=0.4))
flecha(ax, (3.1, 3.4), (4.1, 3.4))
ax.add_patch(Circle((8.6, 3.4), 0.45, fc="white", ec="black", lw=0.8))
ax.text(8.2, 4.2, "micrófono", ha="center", fontsize=7)
ax.text(5.0, 6.2, "CO₂ absorbe, se calienta: presión", ha="center", fontsize=7)

# c) Dispersión láser
ax = axs[1, 0]
ax.set_title("c) Partículas: dispersión láser", fontsize=7.5)
ax.add_patch(Rectangle((0.5, 3.0), 1.2, 0.8, color=G3))
ax.text(1.1, 4.1, "láser", ha="center", fontsize=7)
ax.plot([1.7, 9.0], [3.4, 3.4], color="black", lw=0.8)
ax.add_patch(Circle((5.0, 3.4), 0.3, color=G2, ec="black", lw=0.5))
for dx, dy in ((1.2, 1.6), (-0.6, 1.8), (1.6, 0.8)):
    ax.plot([5.0, 5.0 + dx], [3.4, 3.4 + dy], color=G3, lw=0.6, ls="--")
ax.add_patch(Rectangle((5.6, 5.3), 1.4, 0.5, color="black"))
ax.text(6.3, 6.1, "fotodiodo", ha="center", fontsize=7)
flecha(ax, (5.0, 0.6), (5.0, 2.8), color=G3)
ax.text(5.4, 1.2, "aire", fontsize=7)
ax.text(9.1, 3.4, "trampa", fontsize=7, va="center")

# d) Óxido metálico calentado
ax = axs[1, 1]
ax.set_title("d) Gas: óxido metálico caliente", fontsize=7.5)
ax.add_patch(Rectangle((1, 1.4), 8, 1.0, fc=G1, ec="black", lw=0.6))
ax.text(5, 0.9, "calefactor: 200–400 °C", ha="center", va="center", fontsize=7)
ax.add_patch(Rectangle((1.6, 2.4), 6.8, 0.8, fc=G2, ec="black", lw=0.6))
ax.text(5, 2.8, "óxido metálico", ha="center", va="center", fontsize=7)
ax.add_patch(Rectangle((1.0, 2.4), 0.6, 0.8, color="black"))
ax.add_patch(Rectangle((8.4, 2.4), 0.6, 0.8, color="black"))

for x in (2.6, 4.0, 5.4, 6.8):
    ax.add_patch(Circle((x, 4.6), 0.25, color=G3))
    flecha(ax, (x, 4.3), (x, 3.3))
ax.text(5, 5.3, "gas reductor: retira el O⁻", ha="center", fontsize=7)
ax.text(5, 6.3, "R baja al haber gas", ha="center", fontsize=7)

fig.tight_layout(pad=0.3)
fig.savefig(tiempos.AQUI / "png/20-principios.png", dpi=300)
