"""Figura 57-bytes-por-medida: cuánto ocupa la misma medida según el
camino. Los números salen de calculos/cap57.py (se ejecuta y se lee
su JSON), con sus hipótesis: trama de 57a; JSON de 57b sin espacios;
PUBLISH MQTT con cabecera fija de 2 B y el tema; IPv4 (20 B), UDP
(8 B) y TCP sin opciones (20 B). Sin contar WiFi ni Ethernet.
"""
import json
import subprocess
import sys

import matplotlib.pyplot as plt

import tiempos

r = json.loads(subprocess.run(
    [sys.executable, "-B", str(tiempos.AQUI.parent / "calculos/cap57.py")],
    capture_output=True, text=True, check=True).stdout)
n = {k: int(r[k].split()[0]) for k in ("trama_medida", "json_b",
                                       "udp_ip_b", "mqtt_ip_b")}
etiquetas = ["serie 57a\n(binario)", "JSON\n(solo carga)",
             "UDP/IP\n+ JSON", "MQTT/TCP/IP\n+ JSON"]
valores = [n["trama_medida"], n["json_b"], n["udp_ip_b"], n["mqtt_ip_b"]]
fig, ax = plt.subplots(figsize=(4.7, 2.2))
barras = ax.bar(etiquetas, valores, color=["0.2", "0.5", "0.65", "0.8"],
                edgecolor="black", lw=0.6)
for b, v in zip(barras, valores):
    ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v} B",
            ha="center", fontsize=7)
ax.set_ylabel("bytes por medida")
ax.set_ylim(0, max(valores) * 1.2)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/57-bytes-por-medida.png", dpi=300)
