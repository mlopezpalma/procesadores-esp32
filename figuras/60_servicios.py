"""Figura 60-servicios: los contenedores de infra/base e infra/series,
los puertos que publican en el anfitrión y los volúmenes donde
guardan sus datos. Dentro del recuadro, los servicios se hablan por
la red interna de Compose, por nombre de servicio.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, limpiar, guardar

fig, ax = plt.subplots(figsize=(4.7, 3.1))
ax.add_patch(plt.Rectangle((0.6, -0.35), 4.45, 3.35, fill=False,
                           ls="--", lw=0.7))
ax.text(0.7, 2.9, "red interna de Compose", fontsize=7,
        style="italic", va="top")
servicios = [  # x, y, texto de la caja, debajo
    (0.8, 1.7, "mosquitto 2.1.4\n:1883  :9001", "(mosquitto-datos)"),
    (3.05, 1.7, "influxdb 2.10.1\n:8086", "(influx-datos)"),
    (0.8, 0.1, "telegraf 1.40.4\n(sin puertos)", "(sin volumen)"),
    (3.05, 0.1, "grafana 13.3.2\n:3000", "(grafana-datos)"),
]
for x, y, texto, debajo in servicios:
    caja(ax, x, y, 1.8, 0.8, texto + "\n" + debajo,
         relleno=GRIS_CLARO)
kw = dict(arrowstyle="-|>", lw=0.8, color="black")
ax.annotate("", xy=(1.3, 1.7), xytext=(1.3, 0.9), arrowprops=kw)
ax.text(1.25, 1.25, "MQTT", fontsize=7, ha="right")
ax.annotate("", xy=(3.05, 1.9), xytext=(2.6, 0.7), arrowprops=kw)
ax.text(2.88, 1.1, "HTTP", fontsize=7, ha="left")
ax.annotate("", xy=(4.3, 0.9), xytext=(4.3, 1.7), arrowprops=kw)
ax.text(4.35, 1.25, "Flux", fontsize=7)
caja(ax, -0.9, 1.7, 1.2, 0.7, "placas\nESP32", relleno="white")
ax.annotate("", xy=(0.8, 2.05), xytext=(0.3, 2.05), arrowprops=kw)
caja(ax, 5.25, 0.1, 1.0, 0.7, "navegador", relleno="white")
ax.annotate("", xy=(4.85, 0.45), xytext=(5.25, 0.45), arrowprops=kw)
ax.set_xlim(-0.95, 6.3)
ax.set_ylim(-0.45, 3.05)
limpiar(ax)
guardar(fig, "60-servicios.png")
