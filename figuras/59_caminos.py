"""Figura 59-caminos: cuatro maneras de que una página web hable con
una placa ESP32. Solo dos pasan por la red; las otras dos van por el
cable USB o por la radio Bluetooth, sin servidor de por medio.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, limpiar, guardar

fig, ax = plt.subplots(figsize=(4.7, 2.9))
filas = [  # (y, enlace, intermedio, nota)
    (3.0, "Web Serial\nUSB (CDC o conversor)", None, "sin red"),
    (2.0, "Web Bluetooth\nGATT sobre BLE", None, "sin red"),
    (1.0, "MQTT por WebSocket", "broker\nMosquitto", "ws:// o wss://"),
    (0.0, "HTTP y WebSocket", None, "la placa sirve la página"),
]
for y, enlace, medio, nota in filas:
    caja(ax, 0.0, y, 1.0, 0.6, "Navegador", relleno="white")
    caja(ax, 4.0, y, 1.0, 0.6, "ESP32", relleno=GRIS_CLARO)
    if medio:
        caja(ax, 2.05, y + 0.05, 0.9, 0.5, medio, relleno="white")
        for x0, x1 in ((1.0, 2.05), (2.95, 4.0)):
            ax.annotate("", xy=(x1, y + 0.3), xytext=(x0, y + 0.3),
                        arrowprops=dict(arrowstyle="<|-|>", lw=0.8,
                                        color="black"))
        ax.text(2.5, y + 0.6, enlace, ha="center", va="bottom",
                fontsize=7)
    else:
        ax.annotate("", xy=(4.0, y + 0.3), xytext=(1.0, y + 0.3),
                    arrowprops=dict(arrowstyle="<|-|>", lw=0.8,
                                    color="black"))
        ax.text(2.5, y + 0.36, enlace, ha="center", va="bottom",
                fontsize=7)
    ax.text(5.1, y + 0.3, nota, ha="left", va="center", fontsize=7,
            style="italic", color="0.3")
ax.set_xlim(-0.05, 6.5)
ax.set_ylim(-0.45, 3.75)
limpiar(ax)
guardar(fig, "59-caminos.png")
