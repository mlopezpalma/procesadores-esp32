"""Figura 58-arquitectura: modelo, vista y puente del Panel ESP32.
Los hilos de esp32pc solo ponen eventos en una cola; el hilo de la
ventana los saca cada 100 ms (QTimer o after()) y los pasa al
modelo, que dice qué hay que repintar. Nombres de repo/apps/panel.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

import tiempos

fig, ax = plt.subplots(figsize=(4.7, 3.2))
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.8)
ax.axis("off")


def caja(x, y, w, h, texto, gris="1.0", tam=7):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc=gris, ec="black", lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=tam)


def flecha(a, b, texto="", dx=0.0, dy=0.15):
    ax.annotate("", b, a, arrowprops=dict(arrowstyle="->", lw=0.7))
    if texto:
        ax.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, texto,
                ha="center", fontsize=7)


# hilo de la ventana
ax.add_patch(FancyBboxPatch((0.1, 3.3), 9.8, 3.35,
                            boxstyle="round,pad=0.02,rounding_size=0.1",
                            fc=tiempos.GRIS_CLARO, ec="black", lw=0.6,
                            ls="--"))
ax.text(0.3, 6.35, "hilo de la ventana", fontsize=7, style="italic")
caja(0.4, 4.4, 2.8, 1.6, "vista\npanel_qt.py\no panel_tk.py")
caja(3.9, 4.4, 2.6, 1.6, "modelo\npanel_modelo.py\n(sin Qt ni Tk)")
caja(7.1, 4.4, 2.6, 1.6, "SerieTemporal\nRegistroCsv\n(esp32pc)")
flecha((3.2, 5.55), (3.9, 5.55), "acciones", dy=0.12)
flecha((3.9, 4.85), (3.2, 4.85), "cambios", dy=-0.35)
flecha((6.5, 5.2), (7.1, 5.2))
caja(3.9, 3.5, 2.6, 0.6, "temporizador 100 ms")
# puente y cola
caja(2.9, 1.9, 4.6, 0.9, "panel_puente.py: cola de eventos")
flecha((5.2, 2.8), (5.2, 3.5), "drenar()", dx=0.65, dy=-0.1)
# hilos de fondo
caja(0.1, 0.1, 3.0, 1.2, "hilo del transporte\n(medidas)")
caja(3.5, 0.1, 3.0, 1.2, "hilo de conectar\n(puede tardar)")
caja(6.9, 0.1, 3.0, 1.2, "hilo de enviar\n(espera respuesta)")
for x in (1.6, 5.0, 8.4):
    flecha((x, 1.3), (min(max(x, 3.6), 6.8), 1.9))
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/58-arquitectura.png", dpi=300)
