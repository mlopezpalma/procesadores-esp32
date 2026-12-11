"""Figura 77-energia: corriente del nodo 78a en un despertar con envío LoRaWAN a SF7.

Modelo de python/rastreador/energia.py (no es una medida): arranque, espera del fijo
con el GPS en adquisición, emisión, espera de las dos ventanas de bajada y vuelta al
deep sleep. Escala vertical logarítmica: el reposo está tres órdenes por debajo.
"""
from _mensajes import guardar  # noqa: F401
import matplotlib.pyplot as plt

from lora.aire import tiempo_en_aire_sx126x
from rastreador.energia import Consumos, reposo

c = Consumos()
toa = tiempo_en_aire_sx126x(24, 7, 125e3)
fases = [("dormido", 1.0, reposo(c)),
         ("arranque", c.t_arranque, c.i_cpu),
         ("fijo GPS", c.t_fix, c.i_cpu + c.i_gps_adq),
         ("emisión", toa, c.i_cpu + c.i_tx),
         ("RX1 y RX2", c.t_espera_rx, c.i_cpu + c.i_rx * c.t_rx / c.t_espera_rx),
         ("dormido", 1.0, reposo(c))]
fig, ax = plt.subplots(figsize=(4.7, 2.6))
t = 0.0
for nombre, dur, i in fases:
    ax.fill_between([t, t + dur], [i * 1e3] * 2, 1e-3, step="post", color="0.75", lw=0)
    ax.plot([t, t + dur], [i * 1e3] * 2, color="black", lw=0.9)
    if nombre == "arranque":     # debajo de su escalón, para no pisar el del GPS
        ax.text(t + dur / 2, i * 1e3 * 0.4, nombre, ha="center", va="top", fontsize=7, rotation=90)
    else:
        y = i * 1e3 * (1.6 if nombre != "emisión" else 1.25)
        ax.text(t + dur / 2 + (0.25 if nombre == "emisión" else 0), y, nombre, ha="center", va="bottom",
                fontsize=7)
    t += dur
ax.set_yscale("log")
ax.set_ylim(0.01, 300)
ax.set_xlim(0, t)
ax.set_xlabel("tiempo (s)", fontsize=7)
ax.set_ylabel("corriente (mA)", fontsize=7)
ax.tick_params(labelsize=7)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "78-energia.png")
