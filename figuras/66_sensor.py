"""Figura 66-sensor: mosaico de Bayer y obturador rodante.

Izquierda: filtro de color sobre los fotodiodos, en el orden que da la
hoja de datos del OV2640 (tabla 2: B G en las filas pares y G R en las
impares). Derecha: con obturador rodante cada fila empieza a exponerse
un tLINE después que la anterior; la exposición dura lo mismo para
todas, pero no ocurre a la vez.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans",
                     "savefig.dpi": 300})
TONO = {"R": "0.35", "G": "0.65", "B": "0.88"}

fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.1),
                             gridspec_kw={"width_ratios": [1, 1.5]})
for f in range(6):
    for c in range(6):
        letra = ("B", "G")[c % 2] if f % 2 == 0 else ("G", "R")[c % 2]
        a1.add_patch(plt.Rectangle((c, 5 - f), 1, 1, fc=TONO[letra],
                                   ec="white", lw=0.8))
        a1.text(c + 0.5, 5.5 - f, letra, ha="center", va="center",
                fontsize=7, color="white" if letra == "R" else "black")
a1.set_xlim(0, 6)
a1.set_ylim(-0.9, 6)
a1.set_aspect("equal")
a1.axis("off")
a1.text(3, -0.15, "cada píxel ve un color;\nel DSP interpola los otros dos",
        ha="center", va="top", fontsize=7)

filas, exp, tl = 7, 3.2, 0.9
for k in range(filas):
    y = filas - 1 - k
    a2.add_patch(plt.Rectangle((k * tl, y + 0.15), exp, 0.7, fc="0.8",
                               ec="black", lw=0.6))
    a2.add_patch(plt.Rectangle((k * tl + exp, y + 0.15), 0.45, 0.7,
                               fc="0.3", ec="black", lw=0.6))
a2.text(-0.2, filas - 0.5, "fila 0", ha="right", va="center", fontsize=7)
a2.text(-0.2, 0.5, f"fila {filas - 1}", ha="right", va="center",
        fontsize=7)
a2.annotate("", (exp, filas + 0.35), (0, filas + 0.35),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
a2.text(exp / 2, filas + 0.45, "exposición", ha="center", va="bottom",
        fontsize=7)
a2.annotate("", (tl, -0.35), (0, -0.35),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
a2.text(tl + 0.15, -0.35, "tLINE", ha="left", va="center", fontsize=7)
a2.text(exp + filas * tl - 0.2, filas + 0.45, "lectura (gris oscuro)",
        ha="right", va="bottom", fontsize=7)
a2.set_xlim(-1.5, exp + filas * tl + 0.6)
a2.set_ylim(-0.9, filas + 1.1)
a2.axis("off")
a2.text((exp + filas * tl) / 2, -0.75, "tiempo →", ha="center",
        va="top", fontsize=7)
fig.tight_layout()
fig.savefig("png/66-sensor.png")
