"""Figura 67-sobel: los núcleos de Sobel y su efecto en formas.pgm.

Gx responde a los cambios de izquierda a derecha (bordes verticales) y
Gy, a los de arriba abajo. La salida es |Gx| + |Gy| saturado a 255,
como en vision.h. Abajo: la imagen con ruido, su media 3x3 y el Sobel
de la media.
"""
from _vision_comun import A, leer, imagen, plt

fig = plt.figure(figsize=(4.7, 3.1))
gs = fig.add_gridspec(2, 3, height_ratios=[0.8, 1])
for col, (nombre, nucleo) in enumerate((("Gx", A.NUCLEO_GX),
                                        ("Gy", A.NUCLEO_GY))):
    ax = fig.add_subplot(gs[0, col])
    for i in range(3):
        for j in range(3):
            val = int(nucleo[i, j])
            gris = {-2: "0.35", -1: "0.6", 0: "1.0", 1: "0.85",
                    2: "0.7"}[val]
            ax.add_patch(plt.Rectangle((j, 2 - i), 1, 1, fc=gris,
                                       ec="black", lw=0.7))
            ax.text(j + 0.5, 2.5 - i, f"{val:+d}".replace("-", "−") if val else "0",
                    ha="center", va="center", fontsize=8,
                    color="white" if val == -2 else "black")
    ax.set_xlim(-0.1, 3.1)
    ax.set_ylim(-0.1, 3.1)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"núcleo {nombre}", fontsize=7.5)
ax = fig.add_subplot(gs[0, 2])
ax.axis("off")
ax.text(0.0, 0.5, "G = |Gx| + |Gy|\nsaturado a 255\n\n"
        "cada salida usa los\n8 vecinos del píxel", fontsize=7,
        va="center")
img = leer("ruido.pgm")
suave = A.media3x3(img)
imagen(fig.add_subplot(gs[1, 0]), img, "ruido.pgm")
imagen(fig.add_subplot(gs[1, 1]), suave, "media 3×3")
imagen(fig.add_subplot(gs[1, 2]), A.sobel(suave), "Sobel de la media")
fig.tight_layout()
fig.savefig("png/67-sobel.png")
