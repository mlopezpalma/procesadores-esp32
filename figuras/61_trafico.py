"""Figura 61-trafico: bytes al día que manda un sensor según cuántas
líneas junta en cada petición HTTP. Calculado con
python/series/dimensionado.py: línea real del 61a (86 B) y la
HIPÓTESIS de 350 B de cabeceras por petición, sin TLS.
"""
import sys

import matplotlib.pyplot as plt

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from series import dimensionado as D  # noqa: E402

bl = D.bytes_linea(D.ejemplo_61a())
lotes = [1, 2, 3, 6, 10, 20, 60, 100, 360]
kb = [D.trafico_dia(1, 10, bl, lote=n) / 1000 for n in lotes]
solo_datos = 86400 / 10 * bl / 1000
fig, ax = plt.subplots(figsize=(4.7, 2.0))
ax.plot(lotes, kb, "o-", color="black", ms=3, lw=0.9)
ax.axhline(solo_datos, color="0.5", ls="--", lw=0.8)
ax.text(1, solo_datos * 0.8, "solo las líneas, sin cabeceras", ha="left",
        fontsize=7, color="0.3")
ax.annotate("lote de 6 (61a)", xy=(6, kb[3]), xytext=(12, kb[3] * 1.6),
            fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.set_xscale("log")
ax.set_xlabel("líneas por petición")
ax.set_ylabel("kB al día por sensor")
ax.set_ylim(0, max(kb) * 1.1)
ax.grid(True, color="0.85", lw=0.5)
guardar(fig, "61-trafico.png")
