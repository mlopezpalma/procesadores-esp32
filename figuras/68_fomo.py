"""Figura 68-fomo: una imagen de prueba sintética de 96×96 con discos y
anillos (izquierda) y la rejilla de 12×12 que da la red int8 (derecha):
gris oscuro = probabilidad alta de objeto. Cruces: centros verdaderos;
círculos: centros que calcula fomo.centros().
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from tinyml import datos, fomo, int8  # noqa: E402

MOD = tiempos.AQUI.parent / "python" / "tinyml" / "modelos"
red = int8.Red(MOD / "objetos.npz")
imgs, _, centros = datos.objetos(4000)          # las mismas que en entrenar.py
k = next(i for i in range(3500, 4000) if len(centros[i]) == 4)
img = imgs[k]
q = red.inferir(red.cuantizar((img / 255.0)[None, ..., None]))
prob = int8.softmax(red.descuantizar(q).reshape(12, 12, 3))
pred = fomo.centros(prob, 0.5)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.3))
a1.imshow(img, cmap="gray", vmin=0, vmax=255)
a2.imshow(1 - prob[..., 0], cmap="Greys", vmin=0, vmax=1,
          extent=(0, 96, 96, 0))
for a in (a1, a2):
    for x, y, c in centros[k]:
        a.plot(x, y, "x", color="white" if a is a1 else "0.5", ms=6, mew=1.2)
    for x, y, c, p in pred:
        a.plot(x, y, "o", mfc="none", mec="white" if a is a1 else "black", ms=8, mew=0.9)
        a.text(x + 5, y - 4, datos.CLASES_OBJETOS[c], fontsize=6.5,
               color="white" if a is a1 else "black")
    a.set_xticks([0, 48, 96])
    a.set_yticks([0, 48, 96])
a2.set_xticks(np.arange(0, 97, 8), minor=True)
a2.set_yticks(np.arange(0, 97, 8), minor=True)
a2.grid(which="minor", color="0.85", lw=0.3)
a1.set_title("imagen 96×96", fontsize=7.5)
a2.set_title("rejilla 12×12: 1 − p(fondo)", fontsize=7.5)
fig.tight_layout()
guardar(fig, "68-fomo.png")
