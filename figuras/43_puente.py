"""Figura 43-puente: un Mosquitto local que hace de puente con la nube.

Las placas solo hablan con el broker de casa; el puente reenvía hacia
fuera las medidas (out) y hacia dentro las órdenes (in), con TLS.
"""
import matplotlib.pyplot as plt

from _mensajes import caja, guardar, limpiar

fig, ax = plt.subplots(figsize=(4.7, 2.0))
for y, n in ((1.4, "Placa 1"), (0.8, "Placa 2"), (0.2, "Placa 3")):
    caja(ax, 0.0, y, 0.75, 0.4, n)
    ax.annotate("", xy=(1.3, 0.9), xytext=(0.75, y + 0.2),
                arrowprops=dict(arrowstyle="<|-|>", color="black",
                                lw=0.7))
caja(ax, 1.3, 0.6, 1.1, 0.6, "Mosquitto\nde casa", relleno="0.75")
caja(ax, 3.4, 0.6, 1.1, 0.6, "Broker en\nla nube", relleno="0.75")
caja(ax, 4.85, 0.7, 0.7, 0.4, "Móvil")
ax.annotate("", xy=(3.4, 1.05), xytext=(2.4, 1.05),
            arrowprops=dict(arrowstyle="-|>", color="black", lw=0.9))
ax.annotate("", xy=(2.4, 0.75), xytext=(3.4, 0.75),
            arrowprops=dict(arrowstyle="-|>", color="black", lw=0.9,
                            ls="--"))
ax.text(2.9, 1.3, "out: …/temperatura", ha="center", fontsize=7)
ax.text(2.9, 0.55, "in: …/+/set", ha="center", fontsize=7, va="top")
ax.text(2.9, 1.65, "puente TLS (8883)", ha="center", fontsize=7,
        weight="bold")
ax.annotate("", xy=(4.85, 0.9), xytext=(4.5, 0.9),
            arrowprops=dict(arrowstyle="<|-|>", color="black", lw=0.7))
ax.text(0.37, 1.95, "red de casa", ha="center", fontsize=7,
        style="italic")
ax.text(4.2, 1.95, "Internet", ha="center", fontsize=7, style="italic")
ax.axvline(2.9, ymin=0.0, ymax=0.62, color="0.6", lw=0.6, ls=":")
ax.set_xlim(-0.05, 5.6)
ax.set_ylim(0.1, 2.1)
limpiar(ax)
guardar(fig, "43-puente.png")
