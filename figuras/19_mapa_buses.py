"""Figura 19-mapa-buses: velocidad frente a alcance de cada bus, con los
mismos números que la tabla del capítulo 19 (calculos/cap19.py, lista
BUSES). Ejes logarítmicos: cada división es un factor 10.
"""
import contextlib
import io
import sys

import matplotlib.pyplot as plt

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "calculos"))
with contextlib.redirect_stdout(io.StringIO()):   # cap19 imprime JSON
    from cap19 import BUSES  # noqa: E402

DESPLAZA = {"SPI": (6, 4), "I2S": (6, -9), "SDMMC 4 bits": (6, 3),
            "UART TTL": (6, -3), "CAN": (6, -3), "USB FS": (6, 2),
            "I2C": (6, -3), "1-Wire": (6, -3), "RS-485": (-8, 6),
            "Ethernet": (-10, 6)}
fig, ax = plt.subplots(figsize=(4.7, 3.0))
ax.axvspan(0.03, 0.3, color=tiempos.GRIS_CLARO, lw=0)
ax.text(0.095, 3e3, "dentro de\nla placa", ha="center", fontsize=7,
        color="0.3")
for nombre, bps, m, *_ in BUSES:
    ax.plot(m, bps, "o", color="black", ms=3.5)
    dx, dy = DESPLAZA.get(nombre, (5, 3))
    ax.annotate(nombre, (m, bps), xytext=(dx, dy),
                textcoords="offset points", fontsize=7,
                ha="right" if dx < 0 else "left")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(0.03, 5e3)
ax.set_ylim(1e3, 1e9)
ax.set_xlabel("alcance (m)")
ax.set_ylabel("velocidad (bit/s)")
ax.grid(True, which="major", color="0.85", lw=0.5)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/19-mapa-buses.png", dpi=300)
