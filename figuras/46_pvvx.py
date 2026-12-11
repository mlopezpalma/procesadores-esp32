"""Figura 46-pvvx: la estructura AD del formato «custom» de pvvx con el
ejemplo del README de python-interface del firmware
(12 16 1a 18 5c c8 ee 38 c1 a4 b0 08 c3 14 ca 0a 50 14 05),
decodificada con python/ble/termometros.py.
"""
import sys

import matplotlib.pyplot as plt

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from ble import ad, termometros  # noqa: E402

trama = bytes.fromhex("12161a185cc8ee38c1a4b008c314ca0a501405")
m = termometros.decodificar(ad.decodificar(trama)["servicio"][0x181A])
campos = [(0, 1, "L\n18"), (1, 1, "tipo\n16"),
          (2, 2, "UUID\n0x181A"), (4, 6, f"MAC (al revés)\n{m.mac}"),
          (10, 2, f"T\n{m.temperatura:.2f} °C"),
          (12, 2, f"HR\n{m.humedad:.2f} %"),
          (14, 2, f"pila\n{m.mv} mV"), (16, 1, f"%\n{m.pila}"),
          (17, 1, f"n\n{m.contador}"), (18, 1, f"fl\n{m.flags:02x}")]
fig, ax = plt.subplots(figsize=(4.7, 1.6))
for i, b in enumerate(trama):
    ax.text(i + 0.5, 1.25, f"{b:02x}", ha="center", fontsize=7,
            family="DejaVu Sans Mono")
for k, (x, n, txt) in enumerate(campos):
    ax.add_patch(plt.Rectangle((x, 0), n, 1, ec="black", lw=0.6,
                               fc=("0.95", "0.8")[k % 2]))
    ax.text(x + n / 2, 0.5, txt.replace(".", ","), ha="center",
            va="center", fontsize=7)
ax.text(0, -0.3, "L = longitud de la estructura; n = contador de "
        "medidas; fl = flags (hex)", fontsize=7)
ax.set_xlim(-0.2, 19.2)
ax.set_ylim(-0.5, 1.5)
ax.axis("off")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/46-pvvx.png", dpi=300)
