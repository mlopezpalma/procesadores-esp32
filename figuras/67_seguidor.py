"""Figura 67-seguidor: bandas del seguidor de línea en linea_curva.pgm.

La franja inferior (60 filas) se parte en 3 bandas de 20 filas; en
cada una, los píxeles más oscuros que el umbral dan un centroide
(círculo). La banda 0 es la más cercana al robot; la 2 anticipa la
curva. El error de cada banda va de −1 (izquierda) a +1 (derecha).
"""
from _vision_comun import A, leer, plt

img = leer("linea_curva.pgm")
alto, ancho = img.shape
bandas = A.bandas_linea(img, 60, 3, 100)
fig, ax = plt.subplots(figsize=(3.4, 2.5))
ax.imshow(img, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
for k, (c, s) in enumerate(bandas):
    y1 = alto - 20 * k
    ax.plot([-0.5, ancho - 0.5], [y1 - 20.5] * 2, color="0.4", lw=0.6,
            ls="--")
    if c:
        cx = s / c
        ax.plot(cx, y1 - 10.5, "o", mfc="white", mec="black", ms=5)
        e = A.error_banda(c, s, ancho)
        ax.text(ancho + 2, y1 - 10.5, f"banda {k}: e = {e:+.2f}"
                .replace(".", ",").replace("-", "−"), fontsize=7, va="center")
ax.axvline((ancho - 1) / 2, color="black", lw=0.5, ls=":")
ax.text((ancho - 1) / 2, -2, "centro", ha="center", va="bottom",
        fontsize=7)
ax.set_xlim(-0.5, ancho + 62)
ax.set_xticks([])
ax.set_yticks([])
for lado in ax.spines.values():
    lado.set_visible(False)
fig.tight_layout()
fig.savefig("png/67-seguidor.png")
