"""Figura 67-movimiento: diferencia de dos fotogramas.

El objeto avanza 12 píxeles; |a - b| > 25 marca dos manchas: el sitio
que deja y el que ocupa. El mueble, quieto, no aparece, y el ruido del
sensor (σ ≈ 4 niveles en estas imágenes) queda por debajo del umbral.
"""
from _vision_comun import A, leer, imagen, plt

a, b = leer("movimiento_a.pgm"), leer("movimiento_b.pgm")
mascara, n = A.diferencia(a, b, 25)
fig, ejes = plt.subplots(1, 3, figsize=(4.7, 1.45))
imagen(ejes[0], a, "fotograma n − 1")
imagen(ejes[1], b, "fotograma n")
ejes[2].imshow(mascara, cmap="gray_r", vmin=0, vmax=300,
               interpolation="nearest")
for m in A.manchas(mascara, 20):
    ejes[2].add_patch(plt.Rectangle((m.xmin - 0.5, m.ymin - 0.5),
                                    m.xmax - m.xmin + 1,
                                    m.ymax - m.ymin + 1, fill=False,
                                    ec="black", lw=0.7))
ejes[2].set_title(f"|dif| > 25: {n} px", fontsize=7.5)
ejes[2].set_xticks([])
ejes[2].set_yticks([])
fig.tight_layout()
fig.savefig("png/67-movimiento.png")
