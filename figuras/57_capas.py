"""Figura 57-capas: la biblioteca esp32pc. Cada transporte traduce
sus bytes a Medida y Orden; lo de arriba no sabe por dónde llegaron.
Los nombres son los módulos de repo/python/esp32pc.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

import tiempos

fig, ax = plt.subplots(figsize=(4.7, 3.0))
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.4)
ax.axis("off")


def caja(x, y, w, h, texto, gris="1.0", tam=7):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc=gris, ec="black", lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=tam)


caja(0.1, 5.2, 3.1, 1.0, "línea de órdenes\npython -m esp32pc")
caja(3.45, 5.2, 3.1, 1.0, "registro.py (CSV)\ngrafica.py")
caja(6.8, 5.2, 3.1, 1.0, "Panel ESP32\n(capítulo 58)")
caja(0.1, 3.65, 9.8, 1.15, "transporte.py: conectar(url) · al_medir() · "
     "siguiente() · enviar(Orden)\nmensajes.py: Medida · Orden · "
     "Respuesta", gris=tiempos.GRIS_CLARO)
nombres = [("serie\ntramas\nCRC-16", "pyserial"),
           ("mqtt", "paho-mqtt"), ("udp", "socket"),
           ("http", "requests"), ("ws", "websockets"),
           ("coap", "aiocoap"), ("ble", "bleak")]
w = 9.8 / len(nombres)
for k, (mod, lib) in enumerate(nombres):
    x = 0.1 + k * w
    caja(x + 0.04, 1.75, w - 0.08, 1.5, mod)
    ax.text(x + w / 2, 1.45, lib, ha="center", fontsize=7)
caja(0.1, 0.1, 9.8, 0.95, "ESP32: 57a (serie) · 57b (MQTT, UDP, HTTP) · "
     "41b (WebSocket)\n49d (CoAP) · 45b (BLE) · o simulado.py en las "
     "pruebas", gris=tiempos.GRIS_CLARO)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/57-capas.png", dpi=300)
