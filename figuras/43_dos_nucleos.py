"""Figura 43-dos-nucleos: reparto del proyecto 43d en el tiempo.

Esquema (no es una medida): en el núcleo 1, la tarea de adquisición
despierta cada 1 ms y tarda poco; en el núcleo 0, la pila WiFi, lwIP
y el cliente MQTT trabajan a ráfagas. En un chip de un núcleo, las
ráfagas de red retrasan algunos despertares.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, guardar

fig, axs = plt.subplots(2, 1, figsize=(4.7, 2.3), sharex=True)
rafagas = [(1.3, 2.9), (6.2, 6.9), (8.1, 9.6)]
for ax, titulo, uno in ((axs[0], "ESP32 o S3: dos núcleos", False),
                        (axs[1], "C3 o C6: un núcleo", True)):
    for t in range(0, 11):
        retraso = 0.0
        if uno:
            for a, b in rafagas:
                if a <= t < b:
                    retraso = b - t       # espera a que acabe la ráfaga
        y = 0.2 if not uno else 0.6
        ax.add_patch(plt.Rectangle((t + retraso, y), 0.15, 0.3,
                                   color="black", lw=0))
    for a, b in rafagas:
        y = 0.65 if not uno else 0.6
        ax.add_patch(plt.Rectangle((a, y), b - a, 0.3,
                                   color=GRIS_CLARO, ec="0.4", lw=0.5))
    if not uno:
        ax.text(-0.3, 0.35, "núcleo 1", ha="right", va="center",
                fontsize=7)
        ax.text(-0.3, 0.8, "núcleo 0", ha="right", va="center",
                fontsize=7)
    else:
        ax.text(-0.3, 0.75, "núcleo 0", ha="right", va="center",
                fontsize=7)
    ax.set_title(titulo, fontsize=7.5, loc="left")
    ax.set_ylim(0, 1.1)
    ax.set_yticks([])
    for lado in ("left", "right", "top"):
        ax.spines[lado].set_visible(False)
axs[1].set_xlim(-0.2, 11)
axs[1].set_xlabel("tiempo (ms): negro, adquisición; gris, WiFi y MQTT")
fig.tight_layout()
guardar(fig, "43-dos-nucleos.png")
