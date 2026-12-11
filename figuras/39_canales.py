"""Figura 39-canales: canales WiFi de 2,4 GHz y su solapamiento.

Centro de cada canal: 2407 + 5·n MHz. Arriba, máscaras de 22 MHz
(802.11b, DSSS): solo 1, 6 y 11 no se pisan. Abajo, la parte ocupada
de un canal OFDM (52 subportadoras de 312,5 kHz = 16,25 MHz): con
OFDM puro caben 1, 5, 9 y 13 en Europa. Modelo rectangular (las
máscaras reales tienen faldones que también molestan).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.2), sharex=True)


def dibujar(ax, ancho, destacados, titulo):
    for n in range(1, 14):
        f = 2407 + 5 * n
        dest = n in destacados
        alto = 1.0 if dest else 0.55 + 0.03 * (n % 3)
        ax.add_patch(plt.Rectangle((f - ancho / 2, 0), ancho, alto,
                                   fc="0.75" if dest else "none",
                                   ec="black", lw=0.9 if dest else 0.5,
                                   ls="-" if dest else ":", alpha=0.9))
        ax.text(f, alto + 0.04, str(n), ha="center", va="bottom",
                fontsize=7, weight="bold" if dest else "normal")
    ax.axvspan(2400, 2483.5, color="0.93", zorder=-1)
    ax.set_ylim(0, 1.35)
    ax.set_yticks([])
    ax.set_title(titulo, fontsize=7.5, loc="left")
    for lado in ("left", "right", "top"):
        ax.spines[lado].set_visible(False)


dibujar(a1, 22, (1, 6, 11), "DSSS (802.11b), 22 MHz: 1, 6 y 11 libres")
dibujar(a2, 16.25, (1, 5, 9, 13),
        "OFDM (802.11g/n/ax), 16,25 MHz ocupados: 1, 5, 9 y 13")
a2.set_xlim(2395, 2490)
a2.set_xlabel("frecuencia (MHz); banda de 2400 a 2483,5 MHz en gris")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "39-canales.png"
fig.savefig(salida, dpi=300)
print(salida)
