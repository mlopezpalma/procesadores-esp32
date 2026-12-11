"""Figura 23-nmea-trama: la frase GGA de ejemplo campo a campo.

Frase de ejemplo clásica de NMEA 0183. La suma de control (0x47) es el
XOR de los caracteres entre «$» y «*»; la calcula calculos/cap23.py.
Cada rótulo señala su campo por la posición de sus caracteres en la
frase, medida con la fuente monoespaciada.
"""
import matplotlib.pyplot as plt

import tiempos

FRASE = "$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47"
# (texto del campo, rótulo, nivel: + arriba, − abajo)
CAMPOS = [("GPGGA", "emisor GP\ny tipo GGA", -1),
          ("123519", "hora UTC\n12:35:19", 1),
          ("4807.038,N", "latitud\n48° 07,038′ N", -1),
          ("01131.000,E", "longitud\n11° 31,000′ E", 1),
          (",1,", "calidad\n(1 = GPS)", -1),
          ("08", "satélites", 2),
          ("0.9", "HDOP", -2),
          ("545.4,M", "altitud (m)", 1),
          ("46.9,M", "geoide\n(m)", -1),
          (",,", "sin\nDGPS", 2),
          ("47", "suma", -2)]
fig, ax = plt.subplots(figsize=(4.7, 2.0))
ax.set_xlim(0, 1)
ax.set_ylim(-0.75, 0.75)
ax.axis("off")
fig.subplots_adjust(0, 0, 1, 1)
t = ax.text(0.02, 0, FRASE, family="DejaVu Sans Mono", fontsize=7.4,
            va="center", ha="left")
fig.canvas.draw()
bb = t.get_window_extent().transformed(ax.transData.inverted())
ancho = (bb.x1 - bb.x0) / len(FRASE)
desde = 0
for campo, rotulo, nivel in CAMPOS:
    i = FRASE.index(campo, desde)
    desde = i + len(campo) - (1 if campo.endswith(",") else 0)
    xm = bb.x0 + (i + len(campo) / 2) * ancho
    y0 = 0.07 if nivel > 0 else -0.07
    y1 = 0.22 * nivel + (0.05 if nivel > 0 else -0.05)
    ax.plot([bb.x0 + i * ancho, bb.x0 + (i + len(campo)) * ancho],
            [y0, y0], color="0.4", lw=0.6)
    ax.annotate(rotulo, (xm, y0), (xm, y1), fontsize=7, ha="center",
                va="bottom" if nivel > 0 else "top",
                arrowprops=dict(arrowstyle="-", lw=0.5, color="0.4"))
fig.savefig(tiempos.AQUI / "png/23-nmea-trama.png", dpi=300)
