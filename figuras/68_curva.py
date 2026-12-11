"""Figura 68-curva: curva de aprendizaje del clasificador de formas:
pérdida y acierto por época en entrenamiento y en validación.
"""
import json

import matplotlib.pyplot as plt
import numpy as np

import tiempos
from _mensajes import guardar

MOD = tiempos.AQUI.parent / "python" / "tinyml" / "modelos"


def dibujar(nombre, archivo, con_acierto=True):
    h = json.loads((MOD / nombre).read_text())["historia"]
    ep = np.arange(1, len(h["loss"]) + 1)
    n = 2 if con_acierto else 1
    fig, ejes = plt.subplots(1, n, figsize=(4.7, 1.9))
    ejes = np.atleast_1d(ejes)
    ejes[0].plot(ep, h["loss"], color="black", lw=0.9, label="entrenamiento")
    ejes[0].plot(ep, h["val_loss"], color="0.55", lw=0.9, ls="--", label="validación")
    ejes[0].set_ylabel("pérdida")
    if con_acierto:
        ejes[1].plot(ep, np.array(h["accuracy"]) * 100, color="black", lw=0.9)
        ejes[1].plot(ep, np.array(h["val_accuracy"]) * 100, color="0.55", lw=0.9, ls="--")
        ejes[1].set_ylabel("acierto (%)")
    for a in ejes:
        a.set_xlabel("época")
        a.spines[["top", "right"]].set_visible(False)
    ejes[0].legend(fontsize=7, frameon=False)
    fig.tight_layout()
    guardar(fig, archivo)


if __name__ == "__main__":
    dibujar("formas.json", "68-curva.png")
