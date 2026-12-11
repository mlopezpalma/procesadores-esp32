"""Figura 36.1 — Panel resistivo de cuatro hilos: dos capas de ITO separadas por puntos aislantes.

Arriba, el corte: al apretar, la capa superior toca la inferior. Abajo, el modelo eléctrico al medir X:
la capa X es un divisor resistivo entre X+ (VREF) y X− (GND): V = VREF·x/L; la capa Y, sin corriente, lleva la tensión
del punto de contacto al ADC. Es el principio de la hoja de datos del XPT2046 (figura 11 para Z1 y Z2).
Salida: png/36-resistiva.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.6), gridspec_kw={"height_ratios": [1, 1.2]})
for a in (a1, a2):
    a.set_xlim(0, 10)
    a.axis("off")
# Corte del panel
a1.set_ylim(0, 3)
a1.add_patch(Rectangle((0.5, 0.4), 9, 0.35, facecolor="0.85", edgecolor="black", lw=0.7))
a1.text(5, 0.2, "vidrio con capa de ITO (capa Y)", ha="center", va="top", fontsize=7)
xs = [x / 10 for x in range(10, 95, 8)]
for x in xs:
    if abs(x - 5.6) > 0.5:
        a1.add_patch(Circle((x, 0.85), 0.08, color="0.4"))
a1.plot([0.5, 4.9, 5.6, 6.3, 9.5], [1.4, 1.4, 0.8, 1.4, 1.4], color="black", lw=1.2)
a1.plot([0.5, 4.9, 5.6, 6.3, 9.5], [1.55, 1.55, 0.95, 1.55, 1.55], color="black", lw=1.2)
a1.text(5, 1.75, "lámina flexible con ITO (capa X)", ha="center", fontsize=7)
a1.annotate("dedo", xy=(5.6, 1.0), xytext=(5.6, 2.7), ha="center", fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.8))
a1.text(8.6, 1.1, "puntos\naislantes", fontsize=7, ha="center")
a1.text(5.95, 0.6, "contacto", fontsize=7)
# Modelo eléctrico al medir X
a2.set_ylim(0, 3.6)
a2.plot([1, 9], [2.6, 2.6], color="black", lw=3, solid_capstyle="butt")
for x0 in (1, 3.5, 6.0):
    pass
a2.text(1, 2.95, "X+ = VREF", ha="center", fontsize=7)
a2.text(9, 2.95, "X− = GND", ha="center", fontsize=7)
a2.annotate("", xy=(1, 2.25), xytext=(3.8, 2.25), arrowprops=dict(arrowstyle="<->", lw=0.7))
a2.text(2.4, 2.0, "R₁ ∝ (L − x)", ha="center", fontsize=7)
a2.annotate("", xy=(3.8, 2.25), xytext=(9, 2.25), arrowprops=dict(arrowstyle="<->", lw=0.7))
a2.text(6.4, 2.0, "R₂ ∝ x", ha="center", fontsize=7)
a2.plot([3.8, 3.8], [2.6, 0.9], color="black", lw=0.9)
a2.add_patch(Circle((3.8, 2.6), 0.1, color="black"))
a2.add_patch(Rectangle((3.2, 0.3), 1.2, 0.6, facecolor="white", edgecolor="black", lw=0.8))
a2.text(3.8, 0.6, "ADC", ha="center", va="center", fontsize=7)
a2.text(4.1, 1.45, "capa Y: sin corriente,\nlleva V(x) al ADC", fontsize=7)
a2.text(9.6, 0.5, "V = VREF · x/L\n(x: distancia a X−;\nlineal si la capa\nes homogénea)", ha="right", fontsize=7)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "36-resistiva.png"
fig.savefig(salida, dpi=300)
print(salida)
