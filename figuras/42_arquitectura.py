"""Figura 42-arquitectura: publicar y suscribirse a través de un broker.

Los publicadores no conocen a los suscriptores: solo el broker sabe
quién quiere cada tema. Los filtros con + y # eligen grupos de temas.
"""
import matplotlib.pyplot as plt

from _mensajes import caja, guardar, limpiar

fig, ax = plt.subplots(figsize=(4.7, 2.6))
caja(ax, 2.05, 1.1, 0.8, 0.8, "Broker\n(Mosquitto)", relleno="0.75",
     tam=7.5)
pubs = [("Sensor 42a", 2.6, "libro/a1b2c3/temperatura"),
        ("Relé 42b", 1.5, "libro/d4e5f6/rele"),
        ("Placa 42d", 0.4, "libro/grupo/escena")]
for nombre, y, tema in pubs:
    caja(ax, 0.0, y - 0.18, 0.85, 0.36, nombre)
    ax.annotate("", xy=(2.05, 1.5 + (y - 1.5) * 0.3), xytext=(0.85, y),
                arrowprops=dict(arrowstyle="-|>", lw=0.8, color="black"))
    ax.text(0.0, y - 0.24, "PUB " + tema, fontsize=7, va="top")
subs = [("Panel web", 2.6, "libro/#"),
        ("Home Assistant", 1.5, "libro/+/temperatura"),
        ("Python", 0.4, "libro/+/rele")]
for nombre, y, filtro in subs:
    caja(ax, 3.95, y - 0.18, 1.05, 0.36, nombre)
    ax.annotate("", xy=(3.95, y), xytext=(2.85, 1.5 + (y - 1.5) * 0.3),
                arrowprops=dict(arrowstyle="-|>", lw=0.8, color="black"))
    ax.text(5.0, y - 0.24, "SUB " + filtro, fontsize=7, va="top",
            ha="right")
ax.text(0.42, 3.05, "Publicadores", ha="center", fontsize=7.5,
        weight="bold")
ax.text(4.47, 3.05, "Suscriptores", ha="center", fontsize=7.5,
        weight="bold")
ax.set_xlim(0, 5.0)
ax.set_ylim(-0.15, 3.2)
limpiar(ax)
guardar(fig, "42-arquitectura.png")
