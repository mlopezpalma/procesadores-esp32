"""Figura 7.x — Respuesta de los filtros de entradas de 07d a un rebote y a un pico de una lectura.

Las curvas se calculan con los modelos de repo/calculos/cap07.py, que son los mismos (aritmética
entera incluida) que los filtros de repo/lib/exploracion_libro; la prueba test_exploracion.py
comprueba que coinciden. Una lectura por ciclo de 1 ms. El patrón del rebote es una hipótesis.
Arriba, entradas digitales; abajo, analógicas. Salida: png/07-filtros.png.
"""
import importlib.util
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("cap07", AQUI.parent / "calculos" / "cap07.py")
c7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c7)

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 4.6), gridspec_kw={"height_ratios": [1.25, 1]})

# --- digital: reposo, rebote, pulsado, un pico de una lectura a 0 y pulsado otra vez ---
x = [0, 0, 0] + c7.REBOTE + [1] * 12 + [0] + [1] * 8
n = range(len(x))
filas = [("Lectura bruta", x),
         ("5 iguales", c7.iguales(x)),
         ("Mayoría de 5", c7.mayoria(x)),
         ("Integrador 8/6/2", c7.integrador(x))]
for k, (nombre, y) in enumerate(filas):
    base = (len(filas) - 1 - k) * 1.6
    a1.step(n, [base + v for v in y], where="post", color="black" if k == 0 else "0.35", lw=1.1)
    a1.text(-0.6, base + 0.45, nombre, ha="right", va="center", fontsize=7)
a1.axvspan(3, 3 + len(c7.REBOTE), color="0.88", lw=0)
a1.text(3 + len(c7.REBOTE) / 2, 6.25, "rebote", ha="center", fontsize=7)
pico = 3 + len(c7.REBOTE) + 12
a1.annotate("pico de una lectura", xy=(pico + 0.5, 4.8), xytext=(pico + 3, 5.9), fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.6))
a1.set_yticks([])
a1.set_xlim(0, len(x))
a1.set_ylim(-0.3, 6.6)
a1.set_xlabel("Lectura (una por ciclo de 1 ms)")
a1.set_title("Entradas digitales: rebote y pico de una lectura", fontsize=7.5, loc="left")
for s in ("top", "right", "left"):
    a1.spines[s].set_visible(False)

# --- analógica: escalón al 100 % y, después, un pico de una lectura ---
xa = [0.0] * 3 + [1.0] * 30 + [0.0] * 12 + [1.0] + [0.0] * 24
na = range(len(xa))
a2.step(na, [100 * v for v in xa], where="post", color="0.7", lw=0.9, label="Lectura")
a2.step(na, [100 * v for v in c7.mm_real(xa)], where="post", color="black", lw=1.1, label="Media móvil de 8")
a2.step(na, [100 * v for v in c7.ex_real(xa)], where="post", color="black", lw=1.1, ls="--",
        label="Exponencial, alfa = 1/8")
a2.set_ylabel("% del fondo de escala")
a2.set_xlabel("Lectura (una por ciclo de 1 ms)")
a2.set_xlim(0, len(xa))
a2.set_ylim(-5, 110)
a2.legend(fontsize=7, frameon=False, loc="center right")
a2.set_title("Entrada analógica: escalón y pico de una lectura", fontsize=7.5, loc="left")
a2.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = AQUI / "png" / "07-filtros.png"
fig.savefig(salida, dpi=300)
print(salida)
