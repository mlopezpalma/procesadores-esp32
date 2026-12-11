"""Figura 68-confusion: matriz de confusión del clasificador de formas
int8 sobre las imágenes de prueba sintéticas (python/tinyml/modelos/formas.json).
"""
import json

import matplotlib.pyplot as plt
import numpy as np

import tiempos
from _mensajes import guardar

MOD = tiempos.AQUI.parent / "python" / "tinyml" / "modelos"


def dibujar(nombre, archivo, ancho):
    info = json.loads((MOD / nombre).read_text())
    m = np.array(info["confusion"])
    clases = info["clases"]
    fig, ax = plt.subplots(figsize=(ancho, ancho * 0.8))
    frac = m / m.sum(1, keepdims=True)
    ax.imshow(frac, cmap="Greys", vmin=0, vmax=1)
    for i in range(len(clases)):
        for j in range(len(clases)):
            ax.text(j, i, m[i, j], ha="center", va="center", fontsize=7.5,
                    color="white" if frac[i, j] > 0.5 else "black")
    ax.set_xticks(range(len(clases)), clases, rotation=30, ha="right")
    ax.set_yticks(range(len(clases)), clases)
    ax.set_xlabel("clase que da la red")
    ax.set_ylabel("clase verdadera")
    guardar(fig, archivo)


if __name__ == "__main__":
    dibujar("formas.json", "68-confusion.png", 2.8)
