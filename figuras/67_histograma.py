"""Figura 67-histograma: umbral de Otsu de bimodal.pgm.

La pieza clara sobre la cinta oscura da un histograma con dos
jorobas. La curva es la varianza entre clases de cada umbral t
(normalizada); su máximo es el umbral de Otsu. A la derecha, la
imagen binarizada con ese umbral.
"""
import numpy as np

from _vision_comun import A, leer, imagen, plt

img = leer("bimodal.pgm")
h = A.histograma(img)
t = A.umbral_otsu(h)
k = np.arange(256)
n, st = h.sum(), (k * h).sum()
w0, s0 = np.cumsum(h)[:255], np.cumsum(k * h)[:255]
w1 = n - w0
v = np.where((w0 > 0) & (w1 > 0),
             (n * s0 - w0 * st).astype(float) ** 2 / np.maximum(w0 * w1, 1),
             0)

fig = plt.figure(figsize=(4.7, 2.0))
gs = fig.add_gridspec(1, 3, width_ratios=[1, 1.9, 1])
imagen(fig.add_subplot(gs[0]), img, "bimodal.pgm")
ax = fig.add_subplot(gs[1])
ax.bar(k, h, width=1.0, color="0.55")
ax2 = ax.twinx()
ax2.plot(k[:255], v / v.max(), color="black", lw=0.9)
ax2.set_ylim(0, 1.1)
ax2.set_yticks([])
ax.axvline(t, color="black", ls="--", lw=0.8)
ax.text(t + 4, h.max() * 0.95, f"Otsu: t = {t}", fontsize=7, va="top")
ax.set_xlim(0, 255)
ax.set_xlabel("nivel de gris")
ax.set_ylabel("píxeles")
for lado in ("top", "right"):
    ax.spines[lado].set_visible(False)
    ax2.spines[lado].set_visible(False)
imagen(fig.add_subplot(gs[2]), A.umbralizar(img, t), f"umbral {t}")
fig.tight_layout()
fig.savefig("png/67-histograma.png")
