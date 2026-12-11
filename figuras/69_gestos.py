"""Figura 69-gestos: un ejemplo sintético de cada clase. Arriba, el
módulo de la aceleración (g); abajo, el módulo de la velocidad de giro
(°/s). 64 muestras a 50 Hz: 1,28 s.
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from tinyml import datos  # noqa: E402

x, y = datos.gestos(60, semilla=7)
t = np.arange(datos.MUESTRAS_GESTO) / datos.FS_GESTOS
fig, ejes = plt.subplots(2, 5, figsize=(4.7, 2.2), sharex=True, sharey="row")
for c, nombre in enumerate(datos.CLASES_GESTOS):
    v = x[np.flatnonzero(y == c)[0]]
    ejes[0, c].plot(t, np.linalg.norm(v[:, :3], axis=1), color="black", lw=0.7)
    ejes[1, c].plot(t, np.linalg.norm(v[:, 3:], axis=1), color="0.4", lw=0.7)
    ejes[0, c].set_title(nombre, fontsize=7)
    ejes[1, c].set_xlabel("s", fontsize=7)
    for a in ejes[:, c]:
        a.tick_params(labelsize=6)
        a.spines[["top", "right"]].set_visible(False)
ejes[0, 0].set_ylabel("|a| (g)", fontsize=7)
ejes[1, 0].set_ylabel("|ω| (°/s)", fontsize=7)
fig.tight_layout(pad=0.3)
guardar(fig, "69-gestos.png")
