"""Figura 55-pasarela: arquitectura de la pasarela Modbus TCP -> RTU.

Varios clientes TCP (SCADA o Node-RED, Home Assistant, Python) hablan
con la pasarela por el puerto 502. La pasarela pone las peticiones en
cola (el bus es semidúplex), cambia la cabecera MBAP por la dirección y
el CRC, y espera la respuesta con un plazo. En el bus RS-485, los
esclavos en línea con la terminación en los dos extremos y la
polarización en un solo punto.
"""
import matplotlib.pyplot as plt

from tiempos import GRIS_CLARO  # noqa: F401  (estilo común)

fig, ax = plt.subplots(figsize=(4.7, 3.1))
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.6)
ax.axis("off")


def caja(x, y, w, h, txt, gris="white", lw=0.8, fs=7):
    ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=gris,
                               edgecolor="black", lw=lw))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center",
            fontsize=fs)


def flecha(a, b, txt="", lado="right", doble=True):
    ax.annotate("", b, a, arrowprops=dict(
        arrowstyle="<->" if doble else "->", lw=0.7))
    if txt:
        ax.text((a[0] + b[0]) / 2 + (0.08 if lado == "right" else -0.08),
                (a[1] + b[1]) / 2, txt, fontsize=7, va="center",
                ha="left" if lado == "right" else "right")


for i, t in enumerate(("SCADA /\nNode-RED", "Home\nAssistant",
                       "Python\n(pymodbus)")):
    caja(0.3 + i * 3.3, 5.4, 2.6, 0.95, t)
    flecha((1.6 + i * 3.3, 5.38), (1.6 + i * 3.3 + (1 - i) * 0.0, 4.62))
ax.text(9.95, 5.0, "Modbus TCP\npuerto 502\n(MBAP)", fontsize=7,
        ha="right", va="center")
caja(0.3, 3.2, 9.2, 1.4, "", gris="0.92", lw=1.2)
ax.text(0.45, 4.45, "ESP32 con Ethernet (WT32-ETH01, ESP32-POE) — 55c",
        fontsize=7, va="top")
caja(0.6, 3.35, 2.6, 0.85, "hasta 4\nclientes TCP")
caja(3.6, 3.35, 2.7, 0.85, "cola: una\npetición cada vez")
caja(6.7, 3.35, 2.6, 0.85, "MBAP ⇄ dirección\n+ CRC, plazo")
flecha((3.2, 3.78), (3.6, 3.78), doble=False)
flecha((6.3, 3.78), (6.7, 3.78), doble=False)
flecha((5.0, 3.18), (5.0, 2.45), "UART 8E1 + transceptor\n(DE por RTS)")
# bus
ax.plot([0.5, 9.5], [2.0, 2.0], "k-", lw=1.4)
ax.plot([0.5, 9.5], [1.8, 1.8], "k-", lw=1.4)
ax.text(0.45, 2.0, "A ", ha="right", va="center", fontsize=7)
ax.text(0.45, 1.8, "B ", ha="right", va="center", fontsize=7)
for x in (0.7, 9.3):
    caja(x - 0.18, 1.55, 0.36, 0.7, "", lw=0.6)
    ax.text(x, 1.4, "120 Ω", ha="center", va="top", fontsize=7)
ax.text(8.6, 2.12, "polarización\n(en un solo punto)", ha="right",
        va="bottom", fontsize=7)
for i, (x, t) in enumerate(((2.3, "SDM120\ndir. 1"),
                            (4.6, "PZEM + conv.\ndir. 2"),
                            (6.9, "ESP32 54b\ndir. 10"))):
    ax.plot([x + 0.5, x + 0.5], [1.8, 1.05], "k-", lw=0.7)
    caja(x - 0.3, 0.15, 1.6, 0.9, t)
ax.text(9.95, 0.6, "RS-485,\nen línea,\nramales\ncortos", fontsize=7,
        ha="right", va="center")
fig.tight_layout()
fig.savefig("png/55-pasarela.png", dpi=300)
