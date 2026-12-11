"""Figura 46-caudal: techo teórico de notificaciones en función del
intervalo de conexión (python/ble/enlace.py, caudal_kbit_s): pares
paquete de datos + vacío separados por T_IFS = 150 µs, sin pérdidas.
Tres casos: sin DLE ni MTU grande (PDU 27 B, MTU 23), con DLE (251 B)
y MTU 247 en 1M, y lo mismo en 2M. Los dientes salen de que en cada
evento cabe un número entero de paquetes.
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from ble import enlace  # noqa: E402

ms = np.arange(7.5, 100.1, 1.25)
fig, ax = plt.subplots(figsize=(4.7, 2.4))
for (mtu, pdu, phy), ls, nom in (
        ((23, 27, "1M"), ":", "1M, PDU 27 B, MTU 23"),
        ((247, 251, "1M"), "--", "1M, DLE 251 B, MTU 247"),
        ((247, 251, "2M"), "-", "2M, DLE 251 B, MTU 247")):
    c = [enlace.caudal_kbit_s(x, mtu, pdu, phy) for x in ms]
    ax.plot(ms, c, color="black", ls=ls, lw=1, label=nom)
ax.set_xlabel("intervalo de conexión (ms)")
ax.set_ylabel("caudal útil (kbit/s)")
ax.set_ylim(0, 1500)
ax.legend(fontsize=7, frameon=False, loc="center right")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/46-caudal.png", dpi=300)
