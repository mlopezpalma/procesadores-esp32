"""Figura 55-mbap: la misma petición en Modbus TCP y en Modbus RTU.

Petición «leer 2 registros de retención desde la dirección 0 de la
unidad 10». En TCP, la cabecera MBAP de 7 bytes (identificador de
transacción, protocolo = 0, longitud y unidad, según MODBUS Messaging
on TCP/IP Implementation Guide V1.0b) va delante de la PDU; en RTU, la
dirección va delante y el CRC detrás. La PDU es idéntica.
"""
import matplotlib.pyplot as plt

from tiempos import GRIS_CLARO  # noqa: F401  (estilo y ruta común)
from decodificadores.modbus_rtu import trama_rtu

TCP = bytes.fromhex("000100000006" "0A" "0300000002")
RTU = trama_rtu(0x0A, bytes.fromhex("0300000002"))
W = 0.33

fig, ax = plt.subplots(figsize=(4.7, 2.35))


def fila(y, datos, x0, grupos):
    x = x0
    for i, b in enumerate(datos):
        gris = next(g for a, z, g, _ in grupos if a <= i < z)
        ax.add_patch(plt.Rectangle((x, y), W, 0.5, facecolor=gris,
                                   edgecolor="black", lw=0.6))
        ax.text(x + W / 2, y + 0.25, f"{b:02X}", ha="center",
                va="center", fontsize=7)
        x += W
    for a, z, _, txt in grupos:
        ax.annotate("", (x0 + a * W, y - 0.08), (x0 + z * W, y - 0.08),
                    arrowprops=dict(arrowstyle="<->", lw=0.5))
        ax.text(x0 + (a + z) * W / 2, y - 0.14, txt, ha="center",
                va="top", fontsize=7)


fila(2.0, TCP, 0.0, [(0, 2, "0.75", "transacción\n2 B"),
                     (2, 4, "0.9", "protocolo\n2 B = 0"),
                     (4, 6, "0.75", "longitud\n2 B = 6"),
                     (6, 7, "0.6", "unidad\n1 B"),
                     (7, 12, "white", "PDU: función 03,\ndirección 0, cantidad 2")])
ax.text(0, 2.62, "Modbus TCP (puerto 502): cabecera MBAP + PDU = 12 B",
        fontsize=7.5)
x0 = 4 * W
fila(0.45, RTU, x0, [(0, 1, "0.6", "dirección\n1 B"),
                     (1, 6, "white", "PDU (igual)"),
                     (6, 8, "0.75", "CRC\n2 B")])
ax.text(0, 0.7, "Modbus RTU\n(RS-485):\ndirección + PDU\n+ CRC = 8 B",
        fontsize=7.5, va="center")
ax.annotate("", (x0 + W / 2, 0.97), (6 * W + W / 2, 1.6),
            arrowprops=dict(arrowstyle="->", lw=0.6, color="0.3"))
ax.set_xlim(-0.05, 12 * W + 0.1)
ax.set_ylim(-0.25, 2.85)
ax.axis("off")
fig.tight_layout()
fig.savefig("png/55-mbap.png", dpi=300)
