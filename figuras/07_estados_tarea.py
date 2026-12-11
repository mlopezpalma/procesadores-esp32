"""Figura 7.1 — Estados de una tarea de FreeRTOS y las llamadas que la mueven entre ellos.

Diagrama dibujado con matplotlib a partir de la documentación de FreeRTOS (estados Running, Ready, Blocked y
Suspended). Salida: png/07-estados-tarea.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 3.3))
ax.set_xlim(-1.6, 11.6)
ax.set_ylim(0, 7)
ax.axis("off")
cajas = {"Lista\n(Ready)": (1.6, 3.5), "En ejecución\n(Running)": (8.2, 3.5),
         "Bloqueada\n(Blocked)": (5.0, 0.9), "Suspendida\n(Suspended)": (5.0, 6.1)}
for nombre, (x, y) in cajas.items():
    ax.add_patch(FancyBboxPatch((x - 1.15, y - 0.45), 2.3, 0.9, boxstyle="round,pad=0.05",
                                fc="0.92" if "Running" in nombre else "white", ec="black", lw=0.9))
    ax.text(x, y, nombre, ha="center", va="center", fontsize=7.5)


def flecha(a, b, texto, curva=0.0, dx=0.0, dy=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8, lw=0.8, color="black",
                                 connectionstyle=f"arc3,rad={curva}"))
    ax.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, texto, ha="center", va="center", fontsize=7)


flecha((2.75, 3.75), (7.05, 3.75), "el planificador la elige\n(es la de mayor prioridad)", 0.0, 0, 0.45)
flecha((7.05, 3.25), (2.75, 3.25), "llega otra de más prioridad\no taskYIELD()", 0.0, 0, -0.45)
flecha((7.9, 3.05), (6.1, 1.2), "vTaskDelay, xQueueReceive,\nxSemaphoreTake... (espera)", -0.25, 2.6, -0.55)
flecha((3.9, 1.2), (1.9, 3.05), "llega el dato, el semáforo\no vence la espera", -0.25, -2.5, -0.55)
flecha((7.9, 3.95), (6.1, 5.85), "vTaskSuspend()", 0.25, 1.4, 0.35)
flecha((3.9, 5.85), (1.9, 3.95), "vTaskResume()", 0.25, -1.4, 0.35)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "07-estados-tarea.png"
fig.savefig(salida, dpi=300)
print(salida)
