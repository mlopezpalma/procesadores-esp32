"""Figura 45-anuncio: eventos de anuncio. Arriba, tres eventos con
advInterval = 100 ms y un advDelay pseudoaleatorio de 0 a 10 ms
(Core 6.0, Vol 6 Part B §4.4.2.2.1). Abajo, un evento ampliado: el
mismo paquete de 31 B de datos (376 µs en 1M, calculado en
python/ble/enlace.py) en los canales 37, 38 y 39. El hueco entre
canales depende del controlador y aquí es solo ilustrativo.
"""
import random
import sys

import matplotlib.pyplot as plt

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from ble import enlace  # noqa: E402

random.seed(45)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 2.9),
                             gridspec_kw={"height_ratios": [1, 1.2]})
t = 0.0
inicios = []
for i in range(3):
    inicios.append(t)
    a1.bar(t, 1, width=1.6, color="black", align="edge")
    retardo = random.uniform(0, 10)
    t += 100 + retardo
for i in range(2):
    x0, x1 = inicios[i], inicios[i + 1]
    a1.annotate("", (x1, 1.15), (x0, 1.15),
                arrowprops=dict(arrowstyle="<->", lw=0.6))
    a1.text((x0 + x1) / 2, 1.25,
            f"100 ms + advDelay ({x1 - x0 - 100:.1f} ms)".replace(
                ".", ","), ha="center", fontsize=7)
a1.set_xlim(-5, 230)
a1.set_ylim(0, 1.6)
a1.set_yticks([])
a1.set_xlabel("tiempo (ms)")
t_p = enlace.tiempo_paquete_us(39)
hueco = 150  # solo para dibujar
x = 0
for k, y in ((37, 2), (38, 1), (39, 0)):
    a2.add_patch(plt.Rectangle((x, y + 0.15), t_p, 0.7, fc="0.8",
                               ec="black", lw=0.6))
    a2.text(x + t_p / 2, y + 0.5, f"ADV_IND {t_p:.0f} µs", ha="center",
            va="center", fontsize=7)
    a2.text(-20, y + 0.5, f"canal {k}", ha="right", va="center",
            fontsize=7)
    x += t_p + hueco
a2.set_xlim(-250, x)
a2.set_ylim(-0.1, 3)
a2.set_yticks([])
a2.set_xlabel("tiempo dentro de un evento (µs)")
for ax in (a1, a2):
    for lado in ("right", "top", "left"):
        ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/45-anuncio.png", dpi=300)
