"""Figura 62-tres-caminos: las tres formas de meter un ESP32 en Home
Assistant que compara el capítulo 62. Con MQTT hay un intermediario
(el broker); ESPHome y la API propia hablan directamente con Home
Assistant, pero en la propia hace falta código en los dos lados.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, limpiar, guardar

fig, ax = plt.subplots(figsize=(4.7, 2.5))
kw = dict(arrowstyle="<|-|>", lw=0.8, color="black")
filas = [
    (2, "1. MQTT con\ndescubrimiento", "tu programa\n(Arduino)",
     ["MQTT", "Mosquitto", "MQTT"], "integración\nMQTT"),
    (1, "2. ESPHome", "firmware\nde ESPHome",
     ["API nativa (TCP 6053)"], "integración\nESPHome"),
    (0, "3. API propia", "tu programa\n(Arduino)",
     ["HTTP REST / WebSocket"], "REST o\nlibro_placa"),
]
for y, nombre, lado_placa, enlace, lado_ha in filas:
    ax.text(-0.05, y + 0.25, nombre, ha="right", va="center",
            fontsize=7, weight="bold")
    caja(ax, 0.0, y, 1.2, 0.5, "ESP32\n" + lado_placa, relleno=GRIS_CLARO,
         tam=6.5)
    caja(ax, 3.6, y, 1.35, 0.5, "Home Assistant\n" + lado_ha,
         relleno="white", tam=6.5)
    if len(enlace) == 3:                      # con broker en medio
        caja(ax, 1.85, y + 0.08, 0.9, 0.34, enlace[1], relleno="white")
        for x0, x1, t in ((1.2, 1.85, enlace[0]), (2.75, 3.6, enlace[2])):
            ax.annotate("", xy=(x1, y + 0.25), xytext=(x0, y + 0.25),
                        arrowprops=kw)
            ax.text((x0 + x1) / 2, y + 0.3, t, ha="center", fontsize=7)
    else:
        ax.annotate("", xy=(3.6, y + 0.25), xytext=(1.2, y + 0.25),
                    arrowprops=kw)
        ax.text(2.4, y + 0.3, enlace[0], ha="center", fontsize=7)
ax.set_xlim(-1.15, 5.0)
ax.set_ylim(-0.1, 2.6)
limpiar(ax)
guardar(fig, "62-tres-caminos.png")
