"""Figura 52-inundacion: un mensaje de difusión recorre la malla con hop_limit = 3.

Simulación de python/malla/inundacion.py (reglas de FloodingRouter del firmware
2.7.26): cada nodo retransmite una vez lo que oye por primera vez, espera más
cuanto mejor lo oyó y cancela su retransmisión si oye antes la de otro. El
número de cada nodo es el salto con que recibió el mensaje. Los círculos dobles
retransmitieron; las cruces cancelaron. El nodo R es un ROUTER en un alto.
"""
import random
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from malla.inundacion import Nodo, simular  # noqa: E402

from _mensajes import guardar  # noqa: E402

azar = random.Random(194)
nodos = [Nodo("O", 0.2, 1.5)]
nodos += [Nodo(f"n{i}", azar.uniform(0.6, 5.6), azar.uniform(0.1, 2.9)) for i in range(14)]
nodos.append(Nodo("R", 3.0, 1.6, "ROUTER"))
res = simular(nodos, "O", alcance=1.45, saltos=3)
emisores = {n for _, n, _ in res.emisiones}
fig, ax = plt.subplots(figsize=(4.7, 2.7))
pos = {n.nombre: (n.x, n.y) for n in nodos}
for hijo, padre in res.padre.items():
    (x0, y0), (x1, y1) = pos[padre], pos[hijo]
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", lw=0.6, color="0.45", shrinkA=6, shrinkB=6))
grises = {0: "black", 1: "0.35", 2: "0.6", 3: "0.8", 4: "0.92"}
for n in nodos:
    x, y = pos[n.nombre]
    s = res.salto.get(n.nombre)
    if s is None:
        ax.plot(x, y, "o", ms=9, mfc="white", mec="0.5", mew=0.8)
        ax.text(x, y, "–", ha="center", va="center", fontsize=7)
        continue
    ax.plot(x, y, "o", ms=9, mfc=grises[s], mec="black", mew=0.8)
    if n.nombre in emisores:
        ax.plot(x, y, "o", ms=13, mfc="none", mec="black", mew=0.6)
    if n.nombre in res.canceladas:
        ax.plot(x + 0.17, y + 0.17, "x", ms=4, color="black", mew=0.8)
    etiqueta = "O" if n.nombre == "O" else ("R" if n.rol == "ROUTER" else str(s))
    ax.text(x, y, etiqueta, ha="center", va="center", fontsize=7, color="white" if s <= 1 else "black")
ax.text(0.2, 3.25, f"{res.transmisiones} emisiones para {len(res.salto)} nodos alcanzados; "
        f"{len(res.canceladas)} retransmisiones canceladas", fontsize=7)
ax.set_xlim(-0.1, 5.9)
ax.set_ylim(-0.1, 3.5)
ax.set_aspect("equal")
ax.axis("off")
guardar(fig, "52-inundacion.png")
