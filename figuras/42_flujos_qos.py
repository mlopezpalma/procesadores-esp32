"""Figura 42-flujos-qos: los paquetes de QoS 0, 1 y 2 entre publicador y
broker, y dónde se guarda el mensaje hasta que se libera su id.

Coincide con la secuencia que captura el espía del libro contra un
Mosquitto real (tests/test_mqtt_broker.py).
"""
import matplotlib.pyplot as plt

from _mensajes import carriles, flecha, guardar, limpiar, nota

fig, axs = plt.subplots(1, 3, figsize=(4.7, 2.5), sharey=True)
pasos = {
    "QoS 0": [("→", "PUBLISH")],
    "QoS 1": [("→", "PUBLISH id=10"), ("←", "PUBACK 10")],
    "QoS 2": [("→", "PUBLISH id=10"), ("←", "PUBREC 10"),
              ("→", "PUBREL 10"), ("←", "PUBCOMP 10")],
}
notas = {"QoS 0": "como mucho\nuna vez",
         "QoS 1": "al menos\nuna vez",
         "QoS 2": "exactamente\nuna vez"}
for ax, (titulo, flechas) in zip(axs, pasos.items()):
    carriles(ax, ["Cliente", "Broker"], [0.0, 1.0], 4.6, 0.0)
    y = 4.1
    for sentido, texto in flechas:
        a, b = (0.0, 1.0) if sentido == "→" else (1.0, 0.0)
        flecha(ax, a, b, y, texto, dy=0.25)
        y -= 0.85
    ax.text(0.5, 5.25, titulo, ha="center", fontsize=8, weight="bold")
    nota(ax, 0.5, 0.35, notas[titulo], ha="center")
    ax.set_xlim(-0.25, 1.25)
    ax.set_ylim(0, 5.5)
    limpiar(ax)
fig.tight_layout(w_pad=0.2)
guardar(fig, "42-flujos-qos.png")
