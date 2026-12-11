"""Figura 45-canales: los 40 canales BLE frente a los canales WiFi 1, 6
y 11. Frecuencias de python/ble/enlace.py (Core 6.0, Vol 6 Part A §2 y
Part B §1.4.1; WiFi: 2407 + 5·n MHz). El WiFi se dibuja con su ancho
ocupado en 802.11n HT20 (56 subportadoras de 312,5 kHz, ≈ 17,8 MHz);
cada canal BLE, con su hueco de 2 MHz. Negro: canales de anuncio.
"""
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from ble import enlace  # noqa: E402

fig, ax = plt.subplots(figsize=(4.7, 2.3))
s = enlace.semiancho_wifi("n")
for c in (1, 6, 11):
    f = enlace.frecuencia_wifi(c)
    ax.add_patch(Rectangle((f - s, 0), 2 * s, 1.0, fc="0.85",
                           ec="0.4", lw=0.6))
    ax.text(f, 1.05, f"WiFi {c}\n{f} MHz", ha="center", va="bottom",
            fontsize=7)
for k in range(40):
    f = enlace.frecuencia_le(k)
    anuncio = k >= 37
    ax.add_patch(Rectangle((f - 0.9, 0), 1.8, 0.55 if anuncio else 0.35,
                           fc="black" if anuncio else "white",
                           ec="black", lw=0.5))
    if anuncio:
        ax.text(f, 0.6, f"{k}\n{f}", ha="center", va="bottom",
                fontsize=7, fontweight="bold")
for k in (0, 10, 11, 36):
    f = enlace.frecuencia_le(k)
    ax.text(f, -0.12, str(k), ha="center", va="top", fontsize=7)
ax.text(2441, -0.32, "índice de canal BLE (datos: 0-36, blancos)",
        ha="center", va="top", fontsize=7)
ax.set_xlim(2398, 2484)
ax.set_ylim(-0.5, 1.6)
ax.set_yticks([])
ax.set_xlabel("frecuencia (MHz)")
for lado in ("right", "top", "left"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/45-canales.png", dpi=300)
