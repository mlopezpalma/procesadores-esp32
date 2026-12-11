"""Figura 7.x — Diagrama temporal del ciclo de exploración de 07d.

Ilustrativo, no medido: las duraciones de cada paso son hipótesis (se indican abajo) y el tercer
ciclo lleva una carga extra para que desborde; el aviso que llega durante él se descarta y el
ciclo siguiente espera al próximo aviso. El GPTimer avisa cada 1 ms; la ISR solo notifica;
la tarea lee las entradas (L), filtra (F), ejecuta la lógica (1 ms y, cada 10 ciclos, la de 10 ms)
y escribe la imagen de salidas (E). La salida de diagnóstico está alta mientras dura el ciclo.
Salida: png/07-ciclo.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
T = 1.0                                          # ms
ISR = 0.03
PASOS = [("L", 0.10), ("F", 0.04), ("1", 0.06), ("E", 0.04)]   # supuestos, en ms
EXTRA = {1: ("10", 0.12), 3: ("carga", 1.15)}    # tarea de 10 ms en el ciclo 1; sobrecarga en el 3
N = 6

tramos, diag, desbordes = [], [], []
libre = 0.0
for c in range(N):
    tic = c * T
    if tic < libre:   # el aviso llegó con el ciclo anterior en marcha: desborde, y se descarta
        continue
    t = tic + ISR
    ini = t
    pasos = PASOS[:3] + ([EXTRA[c]] if c in EXTRA else []) + PASOS[3:]
    for nombre, d in pasos:
        tramos.append((nombre, t, d))
        t += d
    diag.append((ini, t))
    libre = t
    if t > (c + 1) * T:
        desbordes.append((c + 1) * T)

fig, ax = plt.subplots(figsize=(4.7, 2.5))
Y_TIC, Y_ISR, Y_TAREA, Y_DIAG = 3.2, 2.4, 1.4, 0.3
for c in range(N + 1):
    ax.annotate("", xy=(c * T, Y_TIC), xytext=(c * T, Y_TIC + 0.45),
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color="black"))
for c in range(N):
    ax.broken_barh([(c * T, ISR)], (Y_ISR - 0.2, 0.4), facecolors="black")
tonos = {"L": "0.55", "F": "0.75", "1": "0.9", "10": "0.4", "carga": "0.25", "E": "0.65"}
for nombre, t, d in tramos:
    ax.broken_barh([(t, d)], (Y_TAREA - 0.3, 0.6), facecolors=tonos[nombre], edgecolor="black", lw=0.4)
    if d >= 0.09:
        ax.text(t + d / 2, Y_TAREA, nombre, ha="center", va="center", fontsize=7,
                color="white" if tonos[nombre] in ("0.25", "0.4") else "black")
xs, ys = [0], [Y_DIAG]
for a, b in diag:
    xs += [a, a, b, b]
    ys += [Y_DIAG, Y_DIAG + 0.5, Y_DIAG + 0.5, Y_DIAG]
xs.append(N * T)
ys.append(Y_DIAG)
ax.plot(xs, ys, color="black", lw=1)
for d in desbordes[:1]:   # el aviso que llega con el ciclo en marcha: se marca y se descarta
    ax.text(d, Y_TIC + 0.7, "desborde: aviso descartado", ha="center", fontsize=7)
    ax.plot([d - 0.12, d + 0.12], [Y_TIC + 0.1, Y_TIC + 0.4], color="black", lw=0.8)
    ax.plot([d - 0.12, d + 0.12], [Y_TIC + 0.4, Y_TIC + 0.1], color="black", lw=0.8)
ax.set_yticks([Y_DIAG + 0.25, Y_TAREA, Y_ISR, Y_TIC + 0.2])
ax.set_yticklabels(["Salida de\ndiagnóstico", "Tarea de\nexploración", "ISR", "Avisos del\nGPTimer"])
ax.set_xlim(-0.1, N * T + 0.05)
ax.set_ylim(0, 4.2)
ax.set_xlabel("Tiempo (ms)")
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "07-ciclo.png"
fig.savefig(salida, dpi=300)
print(salida)
