"""Figura 7.2 — Línea de tiempo del planificador en la inversión de prioridad (proyecto 07b).

Calculada con el modelo del programa (no medida): BAJA (prioridad 1) toma el recurso en t = 0 y necesita 50 ms de
CPU; ALTA (3) lo pide en t = 10 ms; MEDIA (2) quiere 200 ms de CPU desde t = 10 ms. Se ignoran el director y el
coste de los cambios de contexto. Arriba con semáforo binario y abajo con mutex. Salida: png/07-planificador.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
# tramos (tarea, inicio, fin) en ms, deducidos a mano del modelo y comprobados con cap07.py (240 y 40 ms)
semaforo = [("BAJA", 0, 10), ("ALTA", 10, 10.4), ("MEDIA", 10.4, 210.4), ("BAJA", 210.4, 250.4), ("ALTA", 250.4, 251)]
mutex = [("BAJA", 0, 10), ("ALTA", 10, 10.4), ("BAJA", 10.4, 50.4), ("ALTA", 50.4, 51), ("MEDIA", 51, 251)]
filas = {"ALTA": 2, "MEDIA": 1, "BAJA": 0}
tonos = {"ALTA": "0.15", "MEDIA": "0.55", "BAJA": "0.8"}
fig, ejes = plt.subplots(2, 1, figsize=(4.7, 3.2), sharex=True)
for ax, tramos, titulo, espera in ((ejes[0], semaforo, "Semáforo binario", 240), (ejes[1], mutex, "Mutex (herencia de prioridad)", 40)):
    for tarea, a, b in tramos:
        ax.broken_barh([(a, max(b - a, 1.2))], (filas[tarea] - 0.35, 0.7), facecolors=tonos[tarea], edgecolor="black", lw=0.5)
    ax.annotate("", xy=(10, 2.55), xytext=(10 + espera, 2.55), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(10 + espera / 2, 2.75, f"ALTA espera ≈ {espera} ms", ha="center", fontsize=7)
    ax.set_yticks([0, 1, 2])
    ax.set_yticklabels(["BAJA (1)", "MEDIA (2)", "ALTA (3)"])
    ax.set_ylim(-0.6, 3.2)
    ax.set_title(titulo, fontsize=7.5, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
ejes[1].set_xlabel("Tiempo (ms)")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "07-planificador.png"
fig.savefig(salida, dpi=300)
print(salida)
