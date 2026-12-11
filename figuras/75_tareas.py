"""Figura 74-tareas: planificación de los dos núcleos del robot 75a en los primeros 40 ms.

Todas las tareas se liberan a la vez en t = 0 (el instante crítico) y cada núcleo
ejecuta la tarea lista más prioritaria (prioridad fija con expulsión, como FreeRTOS).
Tiempos de cálculo: las hipótesis de python/robot/presupuesto.py (TAREAS_75A).
Cada barra gris es un tramo de CPU; las marcas finas, las liberaciones; el triángulo,
el final de cada trabajo.
"""
from _mensajes import guardar  # noqa: F401  (estilo y salida comunes)
import matplotlib.pyplot as plt

from robot.presupuesto import TAREAS_75A

HORIZONTE, PASO = 40.0, 0.05


def planificar(tareas):
    """Devuelve {nombre: [(inicio, fin), …]} y {nombre: [fin de cada trabajo]}."""
    restante = {t.nombre: 0.0 for t in tareas}
    tramos = {t.nombre: [] for t in tareas}
    finales = {t.nombre: [] for t in tareas}
    n = int(HORIZONTE / PASO)
    for k in range(n):
        ahora = k * PASO
        for t in tareas:
            if abs(ahora / t.periodo_ms - round(ahora / t.periodo_ms)) < 1e-9:
                restante[t.nombre] += t.c_ms
        listas = [t for t in tareas if restante[t.nombre] > 1e-9]
        if not listas:
            continue
        t = max(listas, key=lambda x: x.prioridad)
        restante[t.nombre] -= PASO
        tr = tramos[t.nombre]
        if tr and abs(tr[-1][1] - ahora) < 1e-9:
            tr[-1] = (tr[-1][0], ahora + PASO)
        else:
            tr.append((ahora, ahora + PASO))
        if restante[t.nombre] <= 1e-9:
            finales[t.nombre].append(ahora + PASO)
    return tramos, finales


filas = []
for nucleo in (1, 0):
    tareas = [t for t in TAREAS_75A if t.nucleo == nucleo]
    tramos, finales = planificar(tareas)
    for t in sorted(tareas, key=lambda x: -x.prioridad):
        filas.append((nucleo, t, tramos[t.nombre], finales[t.nombre]))

fig, ax = plt.subplots(figsize=(4.7, 2.9))
for i, (nucleo, t, tramos, finales) in enumerate(filas):
    y = len(filas) - 1 - i
    ax.broken_barh([(a, b - a) for a, b in tramos], (y - 0.3, 0.6), color="0.6", lw=0)
    for k in range(int(HORIZONTE // t.periodo_ms) + 1):
        ax.plot([k * t.periodo_ms] * 2, [y - 0.4, y + 0.4], color="black", lw=0.6)
    for f in finales:
        ax.plot(f, y + 0.42, marker="v", ms=2.5, color="black")
    ax.text(-0.6, y, f"{t.nombre}\n(T = {t.periodo_ms:g} ms)".replace(".", ","),
            ha="right", va="center", fontsize=7)
ax.axhline(len(filas) - 2.5, color="0.3", lw=0.6, ls="--")
ax.text(HORIZONTE + 0.4, len(filas) - 1.5, "núcleo 1", rotation=90, va="center", fontsize=7)
ax.text(HORIZONTE + 0.4, (len(filas) - 3) / 2, "núcleo 0", rotation=90, va="center", fontsize=7)
ax.set_xlim(0, HORIZONTE)
ax.set_ylim(-0.7, len(filas) - 0.3)
ax.set_yticks([])
ax.set_xlabel("tiempo (ms)", fontsize=7)
ax.tick_params(labelsize=7)
for lado in ("left", "right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "75-tareas.png")
