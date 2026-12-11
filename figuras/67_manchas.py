"""Figura 67-manchas: manchas de formas.pgm y su centroide.

Máscara: umbral 100. Cada mancha (conectividad 4) lleva su caja, su
centroide (cruz) y su número de orden, que es el de su primer píxel
leyendo de arriba abajo y de izquierda a derecha.
"""
from _vision_comun import A, leer, imagen, plt

img = leer("formas.pgm")
mascara = A.umbralizar(img, 100)
lista = A.manchas(mascara)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 1.95))
imagen(a1, img, "formas.pgm")
a2.imshow(mascara, cmap="gray_r", vmin=0, vmax=400,
          interpolation="nearest")
for n, m in enumerate(lista):
    a2.add_patch(plt.Rectangle((m.xmin - 0.5, m.ymin - 0.5),
                               m.xmax - m.xmin + 1, m.ymax - m.ymin + 1,
                               fill=False, ec="black", lw=0.7))
    cx, cy = m.centroide
    a2.plot(cx, cy, "k+", ms=6, mew=1.0)
    if m.xmin > 120:                     # junto al borde: a la izquierda
        a2.text(m.xmin - 3, m.ymin + 3 * (m.area < 10) - 1,
                f"{n}: {m.area} px", fontsize=7, ha="right", va="bottom")
    else:
        a2.text(m.xmin, m.ymin - 2, f"{n}: {m.area} px", fontsize=7,
                va="bottom")
a2.set_title("máscara (umbral 100), cajas y centroides", fontsize=7.5)
a2.set_xticks([])
a2.set_yticks([])
fig.tight_layout()
fig.savefig("png/67-manchas.png")
