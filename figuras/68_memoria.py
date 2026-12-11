"""Figura 68-memoria: memoria de cada modelo del libro. Flash: el
.tflite entero. RAM: el mayor par de tensores vivos a la vez (entrada y
salida de una capa), que es lo mínimo que necesita la arena de
TFLite Micro sin contar sus estructuras. Escala logarítmica.
"""
import json
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from tinyml import int8  # noqa: E402

MOD = tiempos.AQUI.parent / "python" / "tinyml" / "modelos"
nombres = {"vibraciones": "vibraciones\n(69)", "gestos": "gestos\n(69)",
           "formas": "formas\n(68)", "objetos": "FOMO\n(68)"}
flash, ram = [], []
for n in nombres:
    info = json.loads((MOD / f"{n}.json").read_text())
    t = int8.Red(MOD / f"{n}.npz").tamanos()
    flash.append(info["bytes_tflite"])
    ram.append(max(t[i] + t[i + 1] for i in range(len(t) - 1)))
persona = json.loads((MOD / "persona_resumen.json").read_text())
etiquetas = list(nombres.values()) + ["personas\n(68b)"]
flash.append(persona["bytes"])
ram.append(persona["vivos"])
x = np.arange(len(etiquetas))
fig, ax = plt.subplots(figsize=(4.7, 2.2))
ax.bar(x - 0.18, np.array(flash) / 1024, 0.36, color="0.35", label="flash: modelo .tflite")
ax.bar(x + 0.18, np.array(ram) / 1024, 0.36, color="0.8", ec="black", lw=0.5,
       label="RAM: tensores vivos")
for xi, f in zip(x, flash):
    ax.text(xi - 0.18, f / 1024 * 1.15, f"{f / 1024:.1f}".replace(".", ","), ha="center", fontsize=6.5)
ax.set_yscale("log")
ax.set_ylabel("KB")
ax.set_xticks(x, etiquetas)
ax.legend(fontsize=7, frameon=False, loc="upper left")
ax.spines[["top", "right"]].set_visible(False)
guardar(fig, "68-memoria.png")
