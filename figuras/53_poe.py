"""Figura 53-poe: balance de potencia de PoE tipo 1 (802.3af).

El PSE entrega 15,4 W a 44 V como mínimo; por el bucle de 20 Ω del
cable circulan 15,4/44 ≈ 0,35 A y se pierden I²R ≈ 2,45 W: al PD le
quedan 12,95 W (tabla de la hoja de datos TPS2379 de TI). Tras un
convertidor CC/CC del 85 % (hipótesis), ≈ 11 W para la placa. A la
derecha, los techos de las clases 1, 2 y 3 en el PD. Mismo cálculo que
calculos/cap53.py.
"""
import matplotlib.pyplot as plt

from tiempos import GRIS  # noqa: F401  (estilo común)

PSE, I = 15.4, 15.4 / 44
PERD = I ** 2 * 20
PD = PSE - PERD
UTIL = PD * 0.85
fig, ax = plt.subplots(figsize=(4.7, 2.5))
pasos = [("PSE\n(conmutador)", PSE, 0, "0.3"),
         ("pérdida en\nel cable", PERD, PD, "0.85"),
         ("PD\n(la placa)", PD, 0, "0.5"),
         ("pérdida\nCC/CC", PD - UTIL, UTIL, "0.85"),
         ("útil a 3,3\no 5 V", UTIL, 0, "0.7")]
for x, (t, h, base, g) in enumerate(pasos):
    ax.bar(x, h, bottom=base, color=g, edgecolor="black", lw=0.6,
           width=0.6)
    ax.text(x, base + h + 0.3, f"{h:.2f} W".replace(".", ","),
            ha="center", fontsize=7)
for y, txt in ((3.84, "clase 1"), (6.49, "clase 2"), (12.95, "clase 3")):
    ax.axhline(y, color="black", lw=0.5, ls=(0, (3, 3)))
    ax.text(5.38, y, txt, fontsize=7, va="center", ha="right",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
ax.set_xticks(range(len(pasos)))
ax.set_xticklabels([p[0] for p in pasos], fontsize=7)
ax.set_ylabel("potencia (W)")
ax.set_xlim(-0.5, 5.4)
ax.set_ylim(0, 17.5)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig("png/53-poe.png", dpi=300)
