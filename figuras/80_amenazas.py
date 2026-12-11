"""Figura 79.x — Modelo de amenazas de un dispositivo IoT del libro: qué se protege, por dónde se ataca y con qué.

En el centro, lo que se protege (firmware, secretos, datos y la función del aparato). Alrededor, las seis superficies
de ataque del capítulo, cada una con su defensa principal. Salida: png/79-amenazas.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 3.9))
ax.set_xlim(0, 10)
ax.set_ylim(-0.25, 7.6)
ax.axis("off")


def caja(x, y, w, h, texto, fc="0.95", lw=1.0, peso="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06", fc=fc, ec="black", lw=lw))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontweight=peso)


caja(3.3, 2.9, 3.4, 1.8, "ESP32\nfirmware · secretos\ndatos · lo que manda\n(relés, cerradura…)", fc="0.82", lw=1.6,
     peso="bold")
sup = [  # x, y, título y defensa
    (0.05, 5.6, "Flash en la mano\nesptool read_flash", "cifrado de flash\nNVS cifrado"),
    (3.3, 5.9, "Puerto serie y JTAG", "descarga segura · JTAG\ndeshabilitado (eFuse)"),
    (6.6, 5.6, "Firmware falso\n(OTA o por cable)", "arranque seguro · OTA\nfirmada con vuelta atrás"),
    (0.05, 0.2, "Red local\n(WiFi, MQTT)", "WPA2/WPA3\nTLS mutuo · ACL"),
    (3.3, 0.05, "Servidor y PC\n(Mosquitto, HA,\nNode-RED)", "sin puertos abiertos\nVPN · actualizaciones"),
    (6.6, 0.2, "Personas y datos\n(cámara, presencia)", "minimizar · RGPD\ncontraseñas únicas"),
]
for x, y, t, d in sup:
    caja(x, y, 3.2, 1.6, f"{t}\n—\n{d}")
    cx, cy = x + 1.65, (y + 1.55 if y < 3 else y)
    tx = min(max(cx, 3.5), 6.5)
    ty = 2.9 if y < 3 else 4.7
    ax.annotate("", xy=(tx, ty), xytext=(cx, cy), arrowprops=dict(arrowstyle="-|>", lw=0.8, color="black"))
fig.tight_layout()
salida = Path(__file__).parent / "png" / "80-amenazas.png"
fig.savefig(salida, dpi=300)
print(salida)
