"""Figura 8.2 — Línea de tiempo de las tareas en cada núcleo (esquema, no medida).

Arriba, un cálculo repartido (caso 1): con un núcleo se hace la parte serie S y luego las dos mitades A y B una tras
otra; con dos, A y B van a la vez y el tiempo total es S + max(A, B) más un pequeño coste de reparto. Abajo, un
pipeline de tres etapas (caso 3) con tiempos supuestos de 0,4 / 1,2 / 0,5 ms por bloque (los mismos del ejemplo de
cap08.py): con un núcleo los bloques salen cada 2,1 ms; con dos, cada 1,2 ms, que es lo que tarda la etapa lenta.
Salida: png/08-linea-tiempo.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.6), gridspec_kw={"height_ratios": [1, 1.15]})
TONO = {"S": "0.3", "A": "0.65", "B": "0.88", "sen": "0.88", "fil": "0.55", "env": "0.8"}


def barra(ax, fila, a, d, clave, texto):
    ax.broken_barh([(a, d)], (fila - 0.32, 0.64), facecolors=TONO[clave], edgecolor="black", lw=0.5)
    if texto:
        ax.text(a + d / 2, fila, texto, ha="center", va="center", fontsize=7,
                color="white" if clave in ("S", "fil") else "black", clip_on=True)


# Panel 1: cálculo repartido. S = 1, A = B = 4 (unidades arbitrarias), coste de reparto 0,3.
barra(a1, 3, 0, 1, "S", "S")
barra(a1, 3, 1, 4, "A", "A")
barra(a1, 3, 5, 4, "B", "B")
barra(a1, 1, 0, 1, "S", "S")
barra(a1, 1, 1.3, 4, "A", "A")
barra(a1, 0, 1.3, 4, "B", "B")
for x, y, t in ((9, 3.55, "T₁ = S + A + B"), (5.3, 1.55, "T₂ = S + máx(A, B) + reparto")):
    a1.annotate("", xy=(0, y), xytext=(x, y), arrowprops=dict(arrowstyle="<->", lw=0.6))
    a1.text(x + 0.15, y, t, va="center", fontsize=7)
a1.set_yticks([3, 1, 0])
a1.set_yticklabels(["1 núcleo", "2 núcleos: núcleo 1", "núcleo 0"])
a1.set_ylim(-0.6, 4.0)
a1.set_xlim(0, 13.5)
a1.set_xticks([])
a1.set_title("Cálculo repartido (caso 1)", fontsize=7.5, loc="left")

# Panel 2: pipeline. Etapas 0,4 / 1,2 / 0,5 ms (S = sensor, F = filtro, E = envío).
ts, tf, te = 0.4, 1.2, 0.5
t = 0
for k in range(3):  # un núcleo: todo seguido
    barra(a2, 3, t, ts, "sen", "S")
    barra(a2, 3, t + ts, tf, "fil", f"F{k}")
    barra(a2, 3, t + ts + tf, te, "env", "E")
    t += ts + tf + te
# dos núcleos: sensor y envío en el núcleo 0, filtro en el 1 (simulación por eventos)
c0 = c1 = 0.0
listo_s, listo_f = [], []
barra(a2, 1, c0, ts, "sen", "S")
c0 += ts
listo_s.append(c0)
for k in range(6):
    barra(a2, 1, c0, ts, "sen", "S")            # el núcleo 0 adelanta el bloque siguiente
    c0 += ts
    listo_s.append(c0)
    inicio = max(c1, listo_s[k])
    barra(a2, 0, inicio, tf, "fil", f"F{k}")
    c1 = inicio + tf
    listo_f.append(c1)
    inicio_e = max(c0, listo_f[k])
    barra(a2, 1, inicio_e, te, "env", "E")      # y envía el que ya está filtrado
    c0 = inicio_e + te
a2.set_yticks([3, 1, 0])
a2.set_yticklabels(["1 núcleo", "2 núcleos: núcleo 0", "núcleo 1"])
a2.set_ylim(-0.6, 3.8)
a2.set_xlim(0, 6.4)
a2.set_xlabel("Tiempo (ms)")
a2.set_title("Pipeline sensor → filtro (F) → envío (caso 3)", fontsize=7.5, loc="left")
for ax in (a1, a2):
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "08-linea-tiempo.png"
fig.savefig(salida, dpi=300)
print(salida)
