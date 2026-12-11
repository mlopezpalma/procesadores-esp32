"""Figura 44-autonomia: días de batería frente al periodo de envío.

Mismas hipótesis que calculos/cap44.py: ESP32-C3, 5 µA en deep sleep
(hoja de datos), regulador de 5 µA, 1000 mAh al 80 %; despertar por
ESP-NOW de 3,65 mA·s y por WiFi + MQTT de 150,9 mA·s; autodescarga de
la LiPo del 2 % al mes (curvas de trazo).
"""
import matplotlib.pyplot as plt

from _mensajes import guardar

I_SUENO = (5 + 5) / 1000            # mA
CAP, UTIL = 1000, 0.8
I_AUTO = 0.02 * CAP / (30 * 24)     # mA


def dias(periodo, q, t, auto):
    i = (q + I_SUENO * (periodo - t)) / periodo + (I_AUTO if auto else 0)
    return CAP * UTIL / i / 24


ps = [10 ** (k / 40) for k in range(40, 161)]     # 10 s … 10 000 s
fig, ax = plt.subplots(figsize=(4.7, 2.6))
for nombre, q, t, ls in (("ESP-NOW", 3.65, 0.071, "-"),
                         ("WiFi + MQTT", 150.9, 1.54, "-.")):
    ax.plot(ps, [dias(p, q, t, False) for p in ps], ls, color="black",
            lw=1.1, label=nombre)
    ax.plot(ps, [dias(p, q, t, True) for p in ps], "--", color="0.45",
            lw=0.8)
ax.plot([], [], "--", color="0.45", lw=0.8, label="con autodescarga")
ax.axvline(300, color="0.7", lw=0.6, ls=":")
ax.text(310, 15, "5 min", fontsize=7, color="0.3")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("periodo entre envíos (s)")
ax.set_ylabel("autonomía (días)")
ax.legend(fontsize=7, frameon=False, loc="upper left")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "44-autonomia.png")
