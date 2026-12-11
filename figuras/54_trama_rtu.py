"""Figura 54-trama-rtu: una transacción Modbus RTU a 9600 baudios 8E1.

Arriba, la petición 11 03 00 6B 00 03 76 87 (leer 3 registros desde
la dirección 107 del esclavo 17, ejemplo de la especificación con su
CRC) y la respuesta, con los silencios de 3,5 caracteres y el tiempo
de respuesta del esclavo (hipótesis: 10 ms). Abajo, un carácter de
11 bits (inicio, 8 datos, paridad par y parada) con la onda del
generador del libro (senal_modbus_rtu).
"""
import matplotlib.pyplot as plt

from tiempos import GRIS, GRIS_CLARO, senal  # noqa: F401
from decodificadores.modbus_rtu import (senal_modbus_rtu, tiempos_rtu,
                                        trama_rtu)

B = 9600
TC, T15, T35 = tiempos_rtu(B)
PET = trama_rtu(0x11, bytes.fromhex("03006B0003"))
RESP = trama_rtu(0x11, bytes.fromhex("0306022B00000064"))
T_ESCLAVO = 10e-3

fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.3),
                             gridspec_kw={"height_ratios": [1.25, 1]})
ms = 1e3
# ---- arriba: bloques de bytes en el tiempo
t = T35
y = 0
a1.plot([0, t * ms], [1, 1], "k-", lw=0.9)
for nombre, trama, inicio in (("petición", PET, T35),
                              ("respuesta", RESP, None)):
    if inicio is None:
        inicio = t + T35 + T_ESCLAVO
        a1.plot([t * ms, inicio * ms], [1, 1], "k-", lw=0.9)
        a1.annotate("", (t * ms, 1.55), (inicio * ms, 1.55),
                    arrowprops=dict(arrowstyle="<->", lw=0.6))
        a1.text((t + inicio) / 2 * ms, 1.62,
                f"t3,5 + respuesta del esclavo\n"
                f"({T35 * ms:.2f} + 10 ms, hipótesis)".replace(".", ","),
                ha="center", va="bottom", fontsize=7)
    t = inicio
    for k, b in enumerate(trama):
        a1.add_patch(plt.Rectangle((t * ms, 0), TC * ms, 1,
                                   facecolor=GRIS_CLARO if k % 2 else
                                   "white", edgecolor="black", lw=0.6))
        a1.text((t + TC / 2) * ms, 0.5, f"{b:02X}", ha="center",
                va="center", fontsize=7, rotation=90)
        t += TC
    a1.text((inicio + len(trama) * TC / 2) * ms, -0.25, nombre,
            ha="center", va="top", fontsize=7)
a1.plot([t * ms, (t + T35) * ms], [1, 1], "k-", lw=0.9)
a1.annotate("", (0, 1.25), (T35 * ms, 1.25),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
a1.text(T35 / 2 * ms, 1.3, f"≥ t3,5\n{T35 * ms:.2f} ms".replace(".", ","),
        ha="center", va="bottom", fontsize=7)
a1.text(T35 * ms, -0.62, "dirección | función | dirección | cantidad | CRC"
        " (byte bajo primero)", fontsize=7, va="top")
a1.set_xlim(0, (t + T35) * ms)
a1.set_ylim(-0.95, 2.55)
a1.set_yticks([])
for lado in ("left", "right", "top"):
    a1.spines[lado].set_visible(False)
a1.set_xlabel("tiempo (ms)")

# ---- abajo: un carácter de 11 bits (el byte 0x03 de la función)
tr = senal_modbus_rtu([b"\x03"], B, 64 * B, silencio=1.0 / B)
xs = [i / tr.fs * 1e6 for i in range(tr.n)]
a2.step(xs, tr.canales["RO"], where="post", color="black", lw=0.9)
tb = 1e6 / B
nombres = ["inicio"] + [f"b{k}" for k in range(8)] + ["paridad", "parada"]
for k, nom in enumerate(nombres):
    x = tb + k * tb
    if k % 2 == 0:
        a2.axvspan(x, x + tb, ymin=0.25, ymax=0.75, color=GRIS_CLARO,
                   lw=0, zorder=0)
    a2.text(x + tb / 2, 1.15, nom, ha="center", va="bottom", fontsize=7,
            rotation=90 if len(nom) > 2 else 0)
a2.annotate("", (tb, -0.35), (12 * tb, -0.35),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
a2.text(6.5 * tb, -0.45, f"1 carácter = 11 bits = {TC * 1e3:.3f} ms"
        .replace(".", ","), ha="center", va="top", fontsize=7)
a2.set_xlim(0, xs[-1])
a2.set_ylim(-1.0, 2.3)
a2.set_yticks([])
for lado in ("left", "right", "top"):
    a2.spines[lado].set_visible(False)
a2.set_xlabel("tiempo (µs)")
fig.tight_layout(h_pad=0.6)
fig.savefig("png/54-trama-rtu.png", dpi=300)
