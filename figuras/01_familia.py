"""Figura 1.2 — La familia ESP32: año de anuncio frente a frecuencia
máxima, con la arquitectura de la CPU. Lee investigacion/variantes.json:
ningún dato se teclea a mano.
"""
import json
from pathlib import Path

from cajas_cap01_03 import guardar, plt

RAIZ = Path(__file__).resolve().parents[2]
datos = json.loads((RAIZ / "investigacion" / "variantes.json")
                   .read_text(encoding="utf-8"))

fig, ax = plt.subplots(figsize=(4.7, 2.7))
desplaz = {"ESP32-S2": (-4, 8), "ESP32-S3": (4, -12), "ESP32-C3": (4, 5),
           "ESP32-C2": (4, -10), "ESP32-H2": (4, -10), "ESP32-C6": (4, 5),
           "ESP32-C5": (4, 5), "ESP32-P4": (-6, -12), "ESP32": (4, 5)}
for d in datos:
    anio = d["anio_lanzamiento"]["valor"]
    mhz = d["frecuencia_max"]["valor"]
    arq = d["arquitectura_cpu"]["valor"]
    nuc = d["nucleos"]["valor"]
    xtensa = arq.startswith("Xtensa")
    ax.scatter(anio, mhz, s=30 + 25 * (nuc - 1),
               marker="o" if xtensa else "s",
               facecolor="white" if xtensa else "0.45",
               edgecolor="black", lw=0.8, zorder=3)
    dx, dy = desplaz.get(d["variante"], (4, 4))
    ax.annotate(d["variante"].replace("ESP32-", ""), (anio, mhz),
                xytext=(dx, dy), textcoords="offset points", fontsize=7)
ax.scatter([], [], marker="o", facecolor="white", edgecolor="black",
           label="Xtensa (LX6/LX7)")
ax.scatter([], [], marker="s", facecolor="0.45", edgecolor="black",
           label="RISC-V")
ax.legend(loc="upper left", fontsize=7, frameon=False)
ax.set_xlabel("Año de anuncio")
ax.set_ylabel("Frecuencia máxima (MHz)")
ax.set_xlim(2015.3, 2023.8)
ax.set_ylim(0, 450)
ax.grid(color="0.88", lw=0.5)
ax.text(2023.7, 15, "Marcador grande: dos núcleos", ha="right",
        fontsize=7, color="0.3")
fig.tight_layout()
guardar(fig, "01-familia.png")
