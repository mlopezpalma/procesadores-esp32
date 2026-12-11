"""Figura 43-banco: latencia y caudal de MQTT según el QoS, MEDIDOS.

Lee python/mqtt/banco-resultados.json, que escribe el banco del libro
(python -m mqtt.banco) contra un Mosquitto local en el mismo PC: es el
lado del PC, sin radio. Izquierda: función de distribución acumulada
de la latencia de ida; derecha: mensajes por segundo.
"""
import json

import matplotlib.pyplot as plt

import tiempos
from _mensajes import guardar

datos = json.loads((tiempos.AQUI.parent / "python" / "mqtt" /
                    "banco-resultados.json").read_text(encoding="utf-8"))
q = datos["qos"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.3),
                             gridspec_kw={"width_ratios": [1.6, 1]})
estilos = {"0": ("-", "black"), "1": ("--", "black"), "2": (":", "black")}
for k, (ls, col) in estilos.items():
    xs = sorted(v / 1000 for v in q[k]["histograma_us"])
    ys = [(i + 1) / len(xs) for i in range(len(xs))]
    a1.plot(xs, ys, ls, color=col, lw=1.1, label=f"QoS {k}")
a1.set_xscale("log")
a1.set_xlabel("latencia de ida (ms)")
a1.set_ylabel("fracción de mensajes")
a1.legend(fontsize=7, frameon=False, loc="lower right")
barras = [q[k]["caudal_msg_s"] for k in ("0", "1", "2")]
a2.bar(["QoS 0", "QoS 1", "QoS 2"], barras, color=["0.2", "0.5", "0.8"],
       edgecolor="black", lw=0.6)
for i, b in enumerate(barras):
    a2.text(i, b, f"{b:,.0f}".replace(",", " "), ha="center",
            va="bottom", fontsize=7)
a2.set_ylabel("mensajes por segundo")
for a in (a1, a2):
    for lado in ("right", "top"):
        a.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "43-banco.png")
