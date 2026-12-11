"""Figura 63-arquitectura: Node-RED en el centro de la casa del
libro. A la izquierda, por dónde le llegan los datos (nodos de
entrada); a la derecha, a dónde los manda (nodos de salida). Entre
paréntesis, el flujo del repositorio que lo hace.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, limpiar, guardar

fig, ax = plt.subplots(figsize=(4.7, 3.3))
entradas = ["MQTT: placas 59b\n(panel, guardar)",
            "HTTP: placas 63a\n(api-placas)",
            "UDP 4210: 57b\n(api-placas)",
            "Serie USB: 57a\n(api-placas)",
            "Modbus RTU: SDM120\n(pasarelas)",
            "MQTT: malla 52\n(pasarelas)"]
salidas = ["Panel Dashboard 2.0\n(panel)",
           "InfluxDB y SQLite\n(guardar)",
           "Telegram y correo\n(guardar)",
           "Home Assistant\n(home-assistant)",
           "MQTT: órdenes y\ndescubrimiento",
           "WebSocket al\nnavegador"]
alto = 0.42
ys = [5 - i * 0.62 for i in range(6)]
caja(ax, 1.85, 1.6, 1.0, 2.6, "Node-RED\n5.0.10\n\nflujos de\nnodos\n\nmsg.payload\nmsg.topic",
     relleno=GRIS_CLARO, tam=7.5)
for y, t in zip(ys, entradas):
    caja(ax, 0.0, y - alto / 2 + 0.1, 1.45, alto, t, relleno="white", tam=7)
    ax.annotate("", xy=(1.85, 2.9 + (y - 3.45) * 0.35),
                xytext=(1.45, y + 0.1),
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color="black"))
for y, t in zip(ys, salidas):
    caja(ax, 3.25, y - alto / 2 + 0.1, 1.45, alto, t, relleno="white", tam=7)
    ax.annotate("", xy=(3.25, y + 0.1),
                xytext=(2.85, 2.9 + (y - 3.45) * 0.35),
                arrowprops=dict(arrowstyle="-|>", lw=0.7, color="black"))
ax.set_xlim(-0.05, 4.75)
ax.set_ylim(1.5, 5.4)
limpiar(ax)
guardar(fig, "63-arquitectura.png")
