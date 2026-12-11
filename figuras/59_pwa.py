"""Figura 59-pwa: qué hace el service worker de la PWA con cada
petición. La cáscara sale de la caché (y se actualiza por detrás);
MQTT.js, con versión fija, solo se descarga una vez; los datos van
por WebSocket y el service worker no los ve.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, limpiar, guardar

fig, ax = plt.subplots(figsize=(4.7, 2.3))
caja(ax, 0.0, 1.0, 1.0, 0.8, "Página\n(app.js)", relleno="white")
caja(ax, 1.9, 1.0, 1.2, 0.8, "Service\nworker (sw.js)",
     relleno=GRIS_CLARO)
caja(ax, 4.0, 1.75, 1.0, 0.55, "Caché\n«placas-v1»", relleno="white")
caja(ax, 4.0, 0.75, 1.0, 0.55, "Red (HTTPS)", relleno="white")
caja(ax, 4.0, -0.25, 1.0, 0.55, "Broker (wss)", relleno="white")


def fl(x0, y0, x1, y1, txt, dx=0.0, dy=0.08, estilo="-|>"):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle=estilo, lw=0.8,
                                color="black"))
    ax.text((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy, txt, ha="center",
            fontsize=7)


fl(1.0, 1.4, 1.9, 1.4, "fetch")
fl(3.1, 1.6, 4.0, 2.0, "1.º", dy=0.12)
fl(3.1, 1.2, 4.0, 1.0, "2.º", dy=-0.25)
fl(1.0, 1.05, 4.0, 0.0, "WebSocket: no pasa por el SW",
   estilo="<|-|>", dx=0.1, dy=-0.42)
ax.text(2.5, 2.45, "cáscara: caché y actualiza;  MQTT.js: solo caché",
        ha="center", fontsize=7, style="italic", color="0.3")
ax.set_xlim(-0.05, 5.1)
ax.set_ylim(-0.4, 2.65)
limpiar(ax)
guardar(fig, "59-pwa.png")
