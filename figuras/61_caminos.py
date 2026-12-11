"""Figura 61-caminos: los cuatro caminos del ESP32 a InfluxDB que
compara el capítulo 61. Solo el primero escribe directamente; los
otros tres pasan por un broker MQTT o por Home Assistant.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, limpiar, guardar

fig, ax = plt.subplots(figsize=(4.7, 2.7))
kw = dict(arrowstyle="-|>", lw=0.8, color="black")
filas = [(3, "1", ["HTTP por lotes"]),
         (2, "2", ["MQTT", "Mosquitto", "Telegraf"]),
         (1, "3", ["MQTT", "Mosquitto", "Node-RED"]),
         (0, "4", ["MQTT o API", "Home Assistant"])]
for y, n, pasos in filas:
    caja(ax, 0.0, y, 0.75, 0.5, f"{n}. ESP32", relleno=GRIS_CLARO)
    caja(ax, 4.25, y, 0.85, 0.5, "InfluxDB", relleno="white")
    cajas = [p for p in pasos if p not in ("MQTT", "HTTP por lotes",
                                           "MQTT o API")]
    enlace = pasos[0]
    xs = [0.75]
    hueco = (4.25 - 0.75) / (len(cajas) + 1)
    for i, c in enumerate(cajas):
        w = 0.09 * len(c) + 0.2          # caja a la medida del texto
        cx = 0.75 + hueco * (i + 1) - w / 2
        caja(ax, cx, y + 0.05, w, 0.4, c, relleno="white")
        xs += [cx, cx + w]
    xs.append(4.25)
    for i in range(0, len(xs), 2):
        ax.annotate("", xy=(xs[i + 1], y + 0.25), xytext=(xs[i], y + 0.25),
                    arrowprops=kw)
    ax.text((xs[0] + xs[1]) / 2, y + 0.3, enlace, ha="center",
            fontsize=7)
ax.set_xlim(-0.05, 5.15)
ax.set_ylim(-0.15, 3.6)
limpiar(ax)
guardar(fig, "61-caminos.png")
