"""Figura 47-zcl: estructura de un dispositivo Zigbee según la ZCL.

Nodo → endpoints → clusters (servidor o cliente) → atributos y comandos, con
la bombilla 47b y el sensor 47a. Los números de cluster, de atributo y de
dispositivo son los de esp_zigbee_zcl_common.h y de las cabeceras de cada
cluster en esp-zigbee-lib 1.6.8 (la del núcleo 3.3.13).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 3.9))


def caja(x, y, w, h, texto, fondo="white", negrita=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc=fondo, ec="black", lw=0.7))
    ax.text(x + 0.1, y + h - 0.1, texto, ha="left", va="top", fontsize=7,
            weight="bold" if negrita else "normal", linespacing=1.2)


def nodo(x0, titulo, ep_titulo, clusters):
    caja(x0, 0.0, 4.6, 7.4, titulo, fondo="0.93", negrita=True)
    caja(x0 + 0.2, 6.0, 4.2, 0.8, "Endpoint 0: ZDO\n(descubrimiento y enlaces)")
    caja(x0 + 0.2, 0.2, 4.2, 5.6, ep_titulo, fondo="0.82", negrita=True)
    y = 4.55
    for texto, alto in clusters:
        y -= alto
        caja(x0 + 0.35, y, 3.9, alto - 0.12, texto)


nodo(0.0, "Nodo bombilla 47b\nIEEE 64 bits, red 16 bits",
     "Endpoint 10\nperfil HA 0x0104\ndisp. 0x0100 On/Off Light",
     [("Basic 0x0000 (servidor)\n 0x0004 ManufacturerName\n 0x0005 ModelIdentifier", 1.35),
      ("On/Off 0x0006 (servidor)\n atrib. 0x0000 OnOff, bool\n órdenes 0x00 Off, 0x01 On,\n"
       " 0x02 Toggle", 1.6),
      ("Identify 0x0003 (servidor)\n atrib. IdentifyTime", 1.05)])
nodo(4.9, "Nodo sensor 47a\nIEEE 64 bits, red 16 bits",
     "Endpoint 10\nperfil HA 0x0104\ndisp. 0x0302 Temp. Sensor",
     [("Temperature Meas. 0x0402\n atrib. 0x0000 MeasuredValue\n int16, centésimas de °C", 1.2),
      ("Rel. Humidity 0x0405\n atrib. 0x0000 MeasuredValue", 0.95),
      ("Power Config. 0x0001\n batería: % y tensión", 0.95),
      ("Informes: orden 0x0A\nReport Attributes", 0.9)])
ax.set_xlim(-0.1, 9.6)
ax.set_ylim(-0.1, 7.5)
ax.set_axis_off()
fig.tight_layout()
salida = Path(__file__).parent / "png" / "47-zcl.png"
fig.savefig(salida, dpi=300)
print(salida)
