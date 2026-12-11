"""Figura 53-caudal: caudal TCP máximo calculado por Ethernet.

RMII: la línea de 100 Mbit/s con tramas de 1460 B de carga TCP. W5500
por SPI a 20 y 40 MHz: cada segmento cruza el SPI como trama completa
(1514 B) más 2 B de longitud MACRAW, 3 B de cabecera SPI y 4 accesos
de 5 B a los punteros (hipótesis), y medio ACK de vuelta. Con 2 y 3
W5500 en el mismo bus a 20 MHz, el bus se reparte. Mismo modelo que
calculos/cap53.py; las medidas con iperf3 están pendientes en placa.
"""
import matplotlib.pyplot as plt

from tiempos import GRIS  # noqa: F401  (estilo común)

MSS = 1460
spi = MSS + 54 + 2 + 3 + 20
ack = (64 + 2 + 3 + 20) / 2


def w5500(mhz):
    return mhz * 1e6 / ((spi + ack) * 8) * MSS * 8 / 1e6


rmii = 100 * MSS / (MSS + 54 + 4 + 8 + 12)
datos = [("RMII\n(LAN8720)", rmii), ("W5500\n40 MHz", w5500(40)),
         ("W5500\n20 MHz", w5500(20)), ("2 × W5500\n20 MHz, c/u",
                                         w5500(20) / 2),
         ("3 × W5500\n20 MHz, c/u", w5500(20) / 3)]
fig, ax = plt.subplots(figsize=(4.7, 2.4))
xs = range(len(datos))
ax.bar(xs, [v for _, v in datos], color=["0.25", "0.55", "0.55",
                                          "0.8", "0.8"],
       edgecolor="black", lw=0.6, width=0.6)
for x, (_, v) in zip(xs, datos):
    ax.text(x, v + 1.5, f"{v:.1f}".replace(".", ","), ha="center",
            fontsize=7)
ax.set_xticks(list(xs))
ax.set_xticklabels([t for t, _ in datos], fontsize=7)
ax.set_ylabel("techo de TCP (Mbit/s)")
ax.set_ylim(0, 110)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig("png/53-caudal.png", dpi=300)
