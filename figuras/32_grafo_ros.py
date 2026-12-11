"""Figura 32.1 — Grafo de nodos y temas de ROS 2 en los dos montajes del capítulo.

Arriba, micro-ROS (32a): el nodo robot_esp32 vive en la placa y habla con el agente micro-ROS del PC por
UDP o por serie (XRCE-DDS); el agente lo presenta como un nodo más de DDS. Abajo, puente propio (32b):
la placa manda texto por UDP y el nodo puente_esp32 (rclpy) publica los mismos temas. En los dos casos,
RViz y teleop_twist_keyboard ven /odom, /imu, /tf y /cmd_vel igual.
Salida: png/32-grafo-ros.png.
"""
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from _robot_comun import guardar, plt

fig, ax = plt.subplots(figsize=(4.7, 3.4))


def caja(x, y, texto, ancho=1.25, alto=0.42, gris="white", ovalo=False):
    estilo = "round,pad=0.02,rounding_size=0.2" if ovalo else "square,pad=0.02"
    ax.add_patch(FancyBboxPatch((x - ancho / 2, y - alto / 2), ancho, alto, boxstyle=estilo,
                                fc=gris, ec="black", lw=0.8))
    ax.text(x, y, texto, ha="center", va="center", fontsize=7)


def flecha(a, b, texto="", dy=0.08, est="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=est, mutation_scale=8, lw=0.8, color="black", ls=ls))
    if texto:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy, texto, ha="center", fontsize=6.5)


for y0, titulo, placa, medio, pc in ((2.4, "32a · micro-ROS", "ESP32\nnodo robot_esp32", "XRCE-DDS\n(UDP 8888 o serie)",
                                      "agente\nmicro-ROS"),
                                     (0.7, "32b · puente propio", "ESP32\n(sin ROS)", "texto por UDP\n8888 / 8889",
                                      "nodo\npuente_esp32")):
    ax.text(-0.2, y0 + 0.55, titulo, fontsize=7.5, weight="bold")
    caja(0.45, y0, placa, gris="0.85")
    flecha((1.1, y0), (2.0, y0), medio, dy=0.3, est="<|-|>")
    caja(2.65, y0, pc, ovalo=True)
for y0 in (2.4, 0.7):
    flecha((3.3, y0), (3.95, 1.55 + (0.1 if y0 > 1 else -0.1)))      # publica
    flecha((4.85, 0.55), (3.3, y0 - 0.12 if y0 > 1 else y0 - 0.05), ls="--")  # /cmd_vel
caja(4.55, 1.55, "/odom  /imu  /tf", ancho=1.15, alto=0.3)
caja(5.35, 2.35, "RViz", ancho=0.7, ovalo=True)
caja(5.35, 0.55, "teleop_twist_\nkeyboard", ancho=1.0, ovalo=True)
flecha((5.1, 1.7), (5.3, 2.12))
ax.text(3.75, 0.98, "/cmd_vel", fontsize=6.5)
ax.set_xlim(-0.3, 6.0)
ax.set_ylim(0.2, 3.1)
ax.axis("off")
fig.tight_layout()
guardar(fig, "32-grafo-ros.png")
