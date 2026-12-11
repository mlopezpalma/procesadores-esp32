"""Figura 70-pasarela: arquitectura de la pasarela LLM del capítulo 71.
Los ESP32 hablan con la pasarela (token de dispositivo); la pasarela
guarda la clave, limita, registra y habla con la API. Las órdenes
vuelven a las placas por MQTT, validadas dos veces.
Los nombres son los módulos de repo/python/llm.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, guardar, limpiar

fig, ax = plt.subplots(figsize=(4.7, 3.5))
kw = dict(arrowstyle="-|>", lw=0.8, color="black", shrinkA=0, shrinkB=0)
placas = [("71c pulsador", 3.55), ("71d cámara", 2.75),
          ("71e voz", 1.95), ("71f relé y luz", 1.0)]
for texto, y in placas:
    caja(ax, 0.0, y, 1.15, 0.5, "ESP32\n" + texto, relleno="white")
ax.add_patch(plt.Rectangle((1.7, 0.85), 1.8, 3.45, facecolor=GRIS_CLARO,
                           edgecolor="black", lw=0.8))
ax.text(2.6, 4.38, "Pasarela (PC o servidor)", ha="center",
        fontsize=7.5, weight="bold")
piezas = ["clave de la API\n(variable de entorno)",
          "token de cada placa\n401 si no vale",
          "límites: 429 y\nRetry-After", "registro de uso\ny coste",
          "voz: Whisper local\ny síntesis", "herramientas:\nlista blanca"]
for i, p in enumerate(piezas):
    caja(ax, 1.8, 3.72 - i * 0.56, 1.6, 0.48, p, relleno="white",
         tam=6.6)
for _, y in placas[:3]:
    ax.annotate("", xy=(1.7, y + 0.25), xytext=(1.15, y + 0.25),
                arrowprops=kw)
ax.text(1.42, 3.27, "HTTP y\ntoken", ha="center", va="center",
        fontsize=6.5)
caja(ax, 3.95, 2.75, 1.0, 0.8, "API de\nClaude", relleno="white")
ax.annotate("", xy=(3.95, 3.2), xytext=(3.5, 3.2), arrowprops=kw)
ax.annotate("", xy=(3.5, 3.05), xytext=(3.95, 3.05), arrowprops=kw)
ax.text(3.72, 3.3, "HTTPS", ha="center", fontsize=6.5)
caja(ax, 3.95, 1.0, 1.0, 0.5, "Mosquitto", relleno="white")
ax.annotate("", xy=(3.95, 1.25), xytext=(3.5, 1.25), arrowprops=kw)
ax.text(3.72, 1.33, "orden", ha="center", fontsize=6.5)
ax.plot([4.45, 4.45, 0.575], [1.0, 0.45, 0.45], color="black", lw=0.8)
ax.annotate("", xy=(0.575, 1.0), xytext=(0.575, 0.45), arrowprops=kw)
ax.text(2.6, 0.27, "MQTT: la placa vuelve a validar la orden",
        ha="center", fontsize=6.8)
ax.set_xlim(-0.05, 5.0)
ax.set_ylim(0.15, 4.5)
limpiar(ax)
guardar(fig, "71-pasarela.png")
