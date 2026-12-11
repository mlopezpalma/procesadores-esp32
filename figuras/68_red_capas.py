"""Figura 68-red-capas: la red de formas capa a capa, con la forma de
cada tensor, sus parámetros y sus multiplicaciones-acumulaciones (MAC).
Los números se leen de python/tinyml/modelos/formas.npz.
"""
import json
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from tinyml import int8  # noqa: E402

MOD = tiempos.AQUI.parent / "python" / "tinyml" / "modelos"
red = int8.Red(MOD / "formas.npz")
clases = json.loads((MOD / "formas.json").read_text())["clases"]


def miles(x):
    return f"{x:,}".replace(",", " ")


filas = [("Entrada", "32×32×1", "imagen en gris, int8", None, None)]
nombres = {int8.CONV: "Conv 3×3 + ReLU", int8.MAXPOOL: "Máx. 2×2",
           int8.FORMA: "Aplanar", int8.DENSA: "Densa"}
for c in red.capas:
    forma = f"{c['sh']}×{c['sw']}×{c['sc']}" if c["tipo"] != int8.DENSA else f"{c['sc']}"
    if c["tipo"] == int8.FORMA:
        forma = f"{c['sh'] * c['sw'] * c['sc']}"
    p = c["pesos"].size + c["sesgos"].size if c["pesos"] is not None else None
    if c["tipo"] == int8.CONV:
        m = c["sh"] * c["sw"] * c["sc"] * c["kh"] * c["kw"] * c["ec"]
    elif c["tipo"] == int8.DENSA:
        m = c["pesos"].size
    else:
        m = None
    filas.append((nombres[c["tipo"]], forma, "", p, m))
filas[-1] = (filas[-1][0], filas[-1][1], "logitos: " + ", ".join(clases), filas[-1][3], filas[-1][4])

fig, ax = plt.subplots(figsize=(4.7, 3.5))
ax.set_xlim(0, 10)
ax.set_ylim(-1.2, len(filas) - 0.2)
ax.axis("off")
ax.text(4.1, len(filas) - 0.45, "tensor de salida", ha="center", fontsize=7, color="0.3")
ax.text(7.2, len(filas) - 0.45, "parámetros", ha="center", fontsize=7, color="0.3")
ax.text(9.0, len(filas) - 0.45, "MAC", ha="center", fontsize=7, color="0.3")
for i, (nombre, forma, nota, p, m) in enumerate(filas):
    y = len(filas) - 1 - i
    gris = "0.85" if nombre.startswith(("Conv", "Densa")) else "white"
    ax.add_patch(FancyBboxPatch((0.1, y - 0.3), 2.8, 0.6, boxstyle="round,pad=0.02",
                                fc=gris, ec="black", lw=0.7))
    ax.text(1.5, y, nombre, ha="center", va="center", fontsize=7.5)
    ax.text(4.1, y, forma, ha="center", va="center", fontsize=7.5)
    if nota:
        ax.text(4.1, y - 0.38, nota, ha="center", va="center", fontsize=6.5, color="0.3")
    if p is not None:
        ax.text(7.2, y, miles(p), ha="center", va="center", fontsize=7.5)
    if m is not None:
        ax.text(9.0, y, miles(m), ha="center", va="center", fontsize=7.5)
    if i:
        ax.annotate("", xy=(1.5, y + 0.3), xytext=(1.5, y + 0.7),
                    arrowprops=dict(arrowstyle="-|>", lw=0.6, color="black"))
ax.text(8.1, -1.0, f"total: {miles(red.parametros())} parámetros y {miles(red.macs())} MAC",
        ha="center", fontsize=7, weight="bold")
guardar(fig, "68-red-capas.png")
