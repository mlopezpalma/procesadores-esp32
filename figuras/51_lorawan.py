"""Figura 51-lorawan: arquitectura de una red LoRaWAN en estrella de estrellas.

Los nodos no se asocian a ninguna pasarela: emiten y cualquier pasarela que los
oiga reenvía la trama por Internet al servidor de red, que elimina los
duplicados, comprueba el MIC con la clave de sesión de red y gestiona la tasa
(ADR). El servidor de unión guarda las claves raíz y atiende el OTAA. El
servidor de aplicación descifra la carga con la clave de sesión de aplicación
y la entrega por MQTT o webhooks (Semtech AN1200.86, apartado 3.1).
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from _mensajes import guardar

fig, ax = plt.subplots(figsize=(4.7, 2.9))
ax.set_xlim(0, 11.2)
ax.set_ylim(0, 6.2)
ax.axis("off")


def caja(x, y, w, h, txt, gris="white", grueso=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", fc=gris, ec="black", lw=grueso))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=7)
    return (x, y, w, h)


def une(a, b, txt="", estilo="-", lado=0.0):
    xa, ya = a[0] + a[2], a[1] + a[3] / 2
    xb, yb = b[0], b[1] + b[3] / 2
    ax.annotate("", xy=(xb, yb), xytext=(xa, ya),
                arrowprops=dict(arrowstyle="-|>", lw=0.7, ls=estilo, color="black", shrinkA=1, shrinkB=1))
    if txt:
        ax.text((xa + xb) / 2, (ya + yb) / 2 + 0.12 + lado, txt, ha="center", va="bottom", fontsize=7)


nodos = [caja(0.1, 4.6 - 1.6 * i, 1.6, 0.8, f"nodo {i + 1}\n(clase A)", "0.9") for i in range(3)]
pas = [caja(2.5, 4.0, 1.8, 0.9, "pasarela 1\n8 canales"), caja(2.5, 1.3, 1.8, 0.9, "pasarela 2\n8 canales")]
ns = caja(5.0, 2.5, 2.2, 1.4, "servidor\nde red\n(duplicados,\nMIC, ADR)", "0.9", 1.2)
js = caja(5.0, 4.6, 2.2, 0.9, "servidor de\nunión (OTAA)")
asv = caja(8.6, 2.5, 2.5, 1.4, "servidor de\naplicación\n(AppSKey,\ndecodificador)")
it = caja(8.85, 0.4, 2.0, 1.0, "MQTT,\nwebhooks")
une(nodos[0], pas[0])
une(nodos[1], pas[0])
une(nodos[1], pas[1])
une(nodos[2], pas[1])
ax.text(1.85, 5.7, "radio LoRa", ha="center", fontsize=7, style="italic")
une(pas[0], ns)
une(pas[1], ns)
ax.text(4.65, 5.7, "Internet\n(TCP/IP)", ha="center", fontsize=7, style="italic")
ax.annotate("", xy=(6.1, 4.6), xytext=(6.1, 3.9), arrowprops=dict(arrowstyle="<|-|>", lw=0.7, color="black"))
une(ns, asv)
ax.annotate("", xy=(9.85, 1.4), xytext=(9.85, 2.5), arrowprops=dict(arrowstyle="-|>", lw=0.7, color="black"))
ax.text(6.1, 0.5, "el nodo 2 llega por\nlas dos pasarelas:\nel servidor de red\nse queda con una copia",
        ha="center", fontsize=7, color="0.3")
guardar(fig, "51-lorawan.png")
