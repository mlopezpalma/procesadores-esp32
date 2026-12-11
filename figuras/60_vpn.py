"""Figura 60-vpn: dos formas de llegar a casa desde fuera.
Arriba, WireGuard: el router de casa reenvía un puerto UDP a la
Raspberry Pi. Abajo, Tailscale: las dos máquinas salen hacia fuera,
se encuentran gracias al servidor de coordinación y abren el túnel
directo atravesando los NAT; si no pueden, el tráfico va cifrado por
un relevo DERP. El router no reenvía ningún puerto.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, limpiar, guardar

fig, ax = plt.subplots(figsize=(4.7, 3.0))
kw = dict(arrowstyle="-|>", lw=0.8, color="black")


def fila(y, titulo):
    ax.text(-0.1, y + 0.95, titulo, fontsize=7.5, weight="bold")
    caja(ax, 0.0, y, 1.0, 0.55, "móvil\n(4G)", relleno="white")
    caja(ax, 2.4, y, 0.9, 0.55, "router\n(NAT)", relleno="white")
    caja(ax, 3.9, y, 1.0, 0.55, "Raspberry\nPi", relleno=GRIS_CLARO)
    ax.annotate("", xy=(3.9, y + 0.27), xytext=(3.3, y + 0.27),
                arrowprops=dict(arrowstyle="<|-|>", lw=0.8,
                                color="black"))


fila(2.0, "WireGuard")
ax.annotate("", xy=(2.4, 2.27), xytext=(1.0, 2.27), arrowprops=kw)
ax.text(1.7, 2.34, "UDP 51820", ha="center", fontsize=7)
ax.text(2.85, 1.92, "puerto abierto\nhacia la Pi", ha="center",
        va="top", fontsize=7, style="italic")
fila(0.0, "Tailscale")
caja(ax, 1.55, 0.85, 1.4, 0.45, "coordinación · DERP", relleno="white")
ax.annotate("", xy=(1.75, 0.85), xytext=(0.5, 0.55),
            arrowprops=dict(arrowstyle="-|>", lw=0.7, ls="--",
                            color="black"))
ax.annotate("", xy=(2.75, 0.85), xytext=(4.4, 0.55),
            arrowprops=dict(arrowstyle="-|>", lw=0.7, ls="--",
                            color="black"))
ax.annotate("", xy=(2.4, 0.27), xytext=(1.0, 0.27),
            arrowprops=dict(arrowstyle="<|-|>", lw=0.8, color="black"))
ax.text(1.7, 0.08, "túnel directo", ha="center", va="top", fontsize=7)
ax.text(2.85, -0.12, "ningún puerto\nabierto", ha="center", va="top",
        fontsize=7, style="italic")
ax.set_xlim(-0.15, 5.0)
ax.set_ylim(-0.55, 3.15)
limpiar(ax)
guardar(fig, "60-vpn.png")
