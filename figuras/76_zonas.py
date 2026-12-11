"""Figura 75 — De la cámara a la red: zonas de privacidad tapadas y reducción a 96 × 96.

Imagen sintética de vigilancia.simulada (320 × 240 en gris, con una «persona»), las dos zonas de
vision.cpp tapadas con vigilancia.imagen.enmascarar y el cuadrado central reducido con
vigilancia.imagen.reducir, lo mismo que hace la placa. Salida: png/75-zonas.png.
"""
import io
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
from vigilancia.imagen import enmascarar, reducir  # noqa: E402
from vigilancia.simulada import ZONAS  # noqa: E402

img = Image.new("L", (320, 240), 170)
d = ImageDraw.Draw(img)
d.rectangle([0, 0, 320, 40], fill=215)            # «la acera de enfrente»
d.rectangle([265, 50, 315, 110], fill=110)        # «la ventana del vecino»
d.rectangle([120, 90, 160, 220], fill=60)
d.ellipse([128, 55, 152, 85], fill=80)
original = np.array(img)
tapada = original.copy()
enmascarar(tapada, ZONAS)
red = reducir(tapada)

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(1, 3, figsize=(4.7, 1.6), gridspec_kw={"width_ratios": [4, 4, 2.4]})
for a, im, tit in ((ax[0], original, "cámara, 320 × 240"), (ax[1], tapada, "zonas tapadas"),
                   (ax[2], red, "red, 96 × 96")):
    a.imshow(im, cmap="gray", vmin=0, vmax=255)
    a.set_title(tit, fontsize=7.5)
    a.set_xticks([])
    a.set_yticks([])
ax[1].add_patch(plt.Rectangle((40, 0), 240, 240, fill=False, ls="--", lw=0.8, color="1"))
ax[1].text(160, 236, "cuadrado central", color="1", ha="center", fontsize=7)
fig.tight_layout()
fig.savefig(AQUI / "png" / "76-zonas.png", dpi=300)
print("png/75-zonas.png")
