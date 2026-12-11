"""Figura 45-paquete: el paquete de anuncio del periférico 45b en la
capa física LE 1M (Core 6.0, Vol 6 Part B §2.1 y §2.3): preámbulo,
Access Address (4 B), cabecera de la
PDU, AdvA y los datos AD (flags + UUID de 128 bits, 21 de 31 B),
generados con python/ble/ad.py, y el CRC de 3 B.
"""
import sys

import matplotlib.pyplot as plt

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from ble import ad, gatt  # noqa: E402

uuid = bytes.fromhex(gatt.SERVICIO_FABRICA.replace("-", ""))[::-1]
datos = ad.construir([(0x01, b"\x06"), (0x07, uuid)])
campos = [("preámbulo", 1, "0.95"), ("Access Address", 4, "0.85"),
          ("cabecera", 2, "0.7"), ("AdvA", 6, "0.85"),
          ("flags", 3, "0.55"), ("UUID 128 bits", 18, "0.75"),
          ("CRC", 3, "0.95")]
fig, ax = plt.subplots(figsize=(4.7, 1.9))
x = 0
arriba = {"preámbulo": 1.9, "Access Address": 1.55, "cabecera": 1.2}
for nombre, n, gris in campos:
    ax.add_patch(plt.Rectangle((x, 0), n, 1, fc=gris, ec="black",
                               lw=0.6))
    if nombre in arriba:      # campos estrechos: rótulo encima
        y = arriba[nombre]
        ax.text(x + n / 2, y, f"{nombre} ({n} B)", ha="left",
                va="center", fontsize=7)
        ax.plot([x + n / 2, x + n / 2], [1, y - 0.1], color="0.3",
                lw=0.5)
    else:
        ax.text(x + n / 2, 0.5, f"{nombre}\n{n} B", ha="center",
                va="center", fontsize=7)
    x += n
ax.text(14, 1.55, "AD: " + datos[:3].hex(" ") + " | "
        + datos[3:6].hex(" ") + " … (18 B)", fontsize=7,
        family="DejaVu Sans Mono")
ax.annotate("", (13 + 21, -0.25), (13, -0.25),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(13 + 10.5, -0.6, "datos AD: 21 de 31 B", ha="center",
        fontsize=7)
ax.text(x, 1.15, f"total {x} B = {x * 8} µs a 1 Mbit/s", ha="right",
        fontsize=7)
ax.set_xlim(-0.5, x + 0.5)
ax.set_ylim(-0.9, 2.1)
ax.axis("off")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/45-paquete.png", dpi=300)
