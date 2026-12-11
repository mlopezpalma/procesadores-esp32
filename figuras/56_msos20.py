"""Figura 56-msos20: del descriptor de dispositivo al conjunto
Microsoft OS 2.0 que hace que Windows cargue WinUSB sin Zadig.

Los largos salen de usbdisp/msos20.py (los mismos bytes que construye
56f); el BOS es el del núcleo 3.3.13 (esp32-hal-tinyusb.c: cabecera,
capacidad WebUSB y capacidad de plataforma MS OS 2.0 con el código
0x02 y el largo 0xB2).
"""
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from usbdisp import msos20  # noqa: E402

d = msos20.analizar(msos20.construir(
    "{37415076-49AB-4F0D-B93F-4C4E9D39987A}"))
L = {x["tipo"]: x["largo"] for x in d}
total = d[0]["total"]

fig, ax = plt.subplots(figsize=(4.7, 3.3))
ax.set_xlim(0, 10)
ax.set_ylim(0, 7.2)
ax.axis("off")


def caja(x, y, w, h, texto, gris="1.0", tam=7, va="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc=gris, ec="black", lw=0.7))
    ty = y + h / 2 if va == "center" else y + h - 0.22
    ax.text(x + 0.12 if va != "center" else x + w / 2, ty, texto,
            ha="left" if va != "center" else "center", va="center",
            fontsize=tam)


# columna izquierda: lo que pide Windows
pasos = ["1. Windows lee el\ndescriptor de dispositivo:\nbcdUSB = 2.10",
         "2. pide el BOS\n(descriptor de tipo 15)",
         "3. petición vendor 0x02\nwIndex = 7\nwLength = 0xB2",
         "4. carga WinUSB\ny registra el GUID"]
for k, p in enumerate(pasos):
    caja(0.1, 5.9 - k * 1.55, 3.4, 1.1, p, tam=7)
    if k < 3:
        ax.annotate("", (1.8, 5.9 - (k + 1) * 1.55 + 1.1),
                    (1.8, 5.9 - k * 1.55),
                    arrowprops=dict(arrowstyle="->", lw=0.7))
# columna derecha: el conjunto, anidado
x0, w = 3.9, 6.0
caja(x0, 0.2, w, 6.8, f"conjunto MS OS 2.0: {total} B (0x{total:02X})",
     gris=tiempos.GRIS_CLARO, va="top")
caja(x0 + 0.15, 5.75, w - 0.3, 0.6,
     f"cabecera · {L['cabecera']} B · Windows 8.1 o posterior")
caja(x0 + 0.15, 0.4, w - 0.3, 5.2,
     f"subconjunto de configuración · {L['configuración']} B",
     va="top")
caja(x0 + 0.3, 0.55, w - 0.6, 4.65,
     f"subconjunto de función, interfaz 0 · {L['función']} B", va="top")
caja(x0 + 0.45, 3.55, w - 0.9, 0.85,
     f"ID compatible · {L['ID compatible']} B\n«WINUSB»")
caja(x0 + 0.45, 0.7, w - 0.9, 2.65,
     f"propiedad del registro · {L['propiedad del registro']} B\n"
     "tipo 7 (REG_MULTI_SZ)\nDeviceInterfaceGUIDs =\n"
     "{37415076-49AB-4F0D-…}", tam=7)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/56-msos20.png", dpi=300)
