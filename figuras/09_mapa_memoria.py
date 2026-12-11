"""Figura 9.1 — Mapa de memoria: la flash de 4 MB con la tabla de particiones del proyecto 09a (leída de su .csv,
dibujada a escala) y, a la derecha, las memorias RAM del chip y qué se guarda en cada una.

La zona de 0x0 a 0x9000 (cargador de arranque y tabla de particiones) no es una partición del .csv: se dibuja aparte.
Salida: png/09-mapa-memoria.png.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
AQUI = Path(__file__).resolve().parent
CSV = AQUI.parent / "proyectos" / "09a-particiones-y-nvs" / "particiones.csv"
filas = [[c.strip() for c in r] for r in csv.reader(l for l in CSV.read_text(encoding="utf-8").splitlines()
                                                     if l.strip() and not l.startswith("#"))]
W, H = 4.7, 3.9
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
TOTAL = 4 * 1024 * 1024
x0, ancho, y_base, alto = 0.75, 1.1, 0.2, 3.35


def y_de(dir_):
    return y_base + alto * (1 - dir_ / TOTAL)   # la dirección 0 arriba


ax.text(x0 + ancho / 2, y_base + alto + 0.17, "Flash de 4 MB (a escala)", ha="center", fontweight="bold")
tramos = [("arranque y tabla", 0, 0x9000)] + [(n, int(d, 16), int(d, 16) + int(t, 16)) for n, _, _, d, t in filas]
grises = {"app0": "0.75", "app1": "0.88", "littlefs": "0.6", "registro": "0.45", "coredump": "0.8"}
ultimo_y = 99.0
llamadas = []
for nombre, a, b in tramos:
    ya, yb = y_de(a), y_de(b)
    ax.add_patch(Rectangle((x0, yb), ancho, ya - yb, facecolor=grises.get(nombre, "white"), edgecolor="black", lw=0.6))
    if ultimo_y - ya > 0.13 or a == 0:        # rótulos de dirección sin pisarse
        ax.text(x0 - 0.05, ya, f"0x{a:X}", ha="right", va="center", fontsize=7)
        ultimo_y = ya
    if ya - yb > 0.16:
        ax.text(x0 + ancho / 2, (ya + yb) / 2, f"{nombre}\n{(b - a) // 1024} KB", ha="center", va="center",
                fontsize=7)
    else:
        llamadas.append((nombre, (ya + yb) / 2, b - a))
ax.text(x0 - 0.05, y_base, "0x400000", ha="right", va="center", fontsize=7)
# particiones pequeñas: rótulo fuera, con línea guía
arriba = [c for c in llamadas if c[1] > y_base + alto / 2]
abajo = [c for c in llamadas if c[1] <= y_base + alto / 2]
for grupo, y_txt0, paso in ((arriba, y_base + alto + 0.02, -0.15), (abajo, y_base + 0.32, -0.15)):
    for k, (nombre, y, tam) in enumerate(grupo):
        yt = y_txt0 + k * paso
        texto = "arranque y tabla de particiones" if nombre.startswith("arranque") else f"{nombre} ({tam // 1024} KB)"
        ax.plot([x0 + ancho, x0 + ancho + 0.12], [y, yt], color="black", lw=0.5)
        ax.text(x0 + ancho + 0.15, yt, texto, va="center", fontsize=7)
# memorias RAM
xr = 3.15
ax.text(xr + 0.75, y_base + alto + 0.17, "RAM del chip", ha="center", fontweight="bold")
cajas = [("SRAM interna", "variables, pilas, montón,\ncolas; código IRAM_ATTR\nSe pierde en deep sleep", "0.88", 2.3),
         ("SRAM RTC / LP", "RTC_DATA_ATTR, programa\ndel ULP o del LP core\nSe conserva en deep sleep", "0.7", 1.35),
         ("PSRAM (externa)", "búferes grandes: ps_malloc\nmás lenta, vía caché\nSe pierde en deep sleep", "white", 0.4)]
for titulo, texto, gris, y in cajas:
    ax.add_patch(Rectangle((xr, y), 1.5, 0.85, facecolor=gris, edgecolor="black", lw=0.6,
                           ls="--" if "PSRAM" in titulo else "-"))
    ax.text(xr + 0.75, y + 0.68, titulo, ha="center", fontweight="bold", fontsize=7)
    ax.text(xr + 0.75, y + 0.32, texto, ha="center", va="center", fontsize=7)
fig.savefig(AQUI / "png" / "09-mapa-memoria.png", dpi=300)
print(AQUI / "png" / "09-mapa-memoria.png")
