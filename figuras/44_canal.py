"""Figura 44-canal: pasarela con WiFi y ESP-NOW en el mismo canal, y
búsqueda del canal por el sensor 44d (30 ms de espera por canal).

El router fija el canal (aquí el 6). El sensor prueba el canal que
guardó en la memoria RTC; si no hay ACK, recorre del 1 al 13.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, guardar

fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 2.9),
                             gridspec_kw={"height_ratios": [1.1, 1]})
caja(a1, 0.0, 0.4, 0.9, 0.5, "Router\ncanal 6")
caja(a1, 2.0, 0.4, 1.0, 0.5, "Pasarela 44c", relleno="0.75")
caja(a1, 4.0, 0.9, 0.9, 0.4, "Sensor 44d")
caja(a1, 4.0, 0.0, 0.9, 0.4, "Sensor 44d")
a1.annotate("", xy=(0.9, 0.65), xytext=(2.0, 0.65),
            arrowprops=dict(arrowstyle="<|-|>", color="black", lw=0.8))
a1.text(1.45, 0.72, "WiFi + MQTT", ha="center", fontsize=7)
for y in (1.1, 0.2):
    a1.annotate("", xy=(3.0, 0.65), xytext=(4.0, y),
                arrowprops=dict(arrowstyle="-|>", color="black", lw=0.8,
                                ls="--"))
a1.text(3.5, 1.05, "ESP-NOW\ncanal 6", ha="center", fontsize=7)
a1.set_xlim(-0.1, 5.0)
a1.set_ylim(-0.1, 1.4)
a1.set_axis_off()
t = 0
for c in range(1, 7):
    ok = c == 6
    a2.add_patch(plt.Rectangle((t, 0.2), 30 if not ok else 2, 0.5,
                               facecolor="0.3" if ok else GRIS_CLARO,
                               edgecolor="white", lw=1.5))
    a2.text(t + (15 if not ok else 1), 0.85, f"c{c}", ha="center",
            fontsize=7)
    t += 30 if not ok else 2
a2.text(t + 3, 0.45, "ACK en el canal 6:\nse guarda en RTC", fontsize=7,
        va="center")
a2.set_xlim(0, 200)
a2.set_ylim(0, 1.1)
a2.set_yticks([])
a2.set_xlabel("tiempo del primer despertar (ms)")
for lado in ("left", "right", "top"):
    a2.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "44-canal.png")
