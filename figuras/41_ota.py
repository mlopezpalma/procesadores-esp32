"""Figura 41-ota: actualización OTA con dos ranuras y vuelta atrás.

Arriba, la tabla de particiones default.csv del núcleo 3.3.13 en una
flash de 4 MB (direcciones y tamaños del archivo). Abajo, los estados
de la imagen nueva: se escribe en la ranura libre, otadata la marca
para el siguiente arranque, arranca «pendiente de verificar» y el
programa la valida o la rechaza (y el cargador vuelve a la anterior).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.9),
                             gridspec_kw={"height_ratios": [1, 1.7]})
particiones = [("arranque", 0x0, 0x9000, "1.0"), ("nvs", 0x9000, 0x5000, "0.8"),
               ("otadata", 0xE000, 0x2000, "0.5"),
               ("app0 (ota_0)", 0x10000, 0x140000, "0.92"),
               ("app1 (ota_1)", 0x150000, 0x140000, "1.0"),
               ("spiffs", 0x290000, 0x160000, "0.8"),
               ("coredump", 0x3F0000, 0x10000, "0.6")]
for nombre, ini, tam, gris in particiones:
    a1.add_patch(plt.Rectangle((ini, 0), tam, 1, fc=gris, ec="black",
                               lw=0.6))
    if tam > 0x100000:
        a1.text(ini + tam / 2, 0.5, f"{nombre}\n{tam // 1024} KiB",
                ha="center", va="center", fontsize=7)
a1.text(0x8000, 1.15, "arranque, nvs,\notadata", ha="center",
        va="bottom", fontsize=6.8)
a1.text(0x3F8000, 1.15, "coredump", ha="center", va="bottom",
        fontsize=6.8)
a1.set_xlim(0, 0x400000)
a1.set_ylim(0, 1.8)
a1.set_yticks([])
a1.set_xticks([0, 0x100000, 0x200000, 0x300000, 0x400000],
              ["0", "1 MiB", "2 MiB", "3 MiB", "4 MiB"])
for lado in ("left", "right", "top"):
    a1.spines[lado].set_visible(False)
a2.set_xlim(0, 12)
a2.set_ylim(0, 6)
a2.axis("off")
estados = {"escrita en\nla ranura libre": (1.6, 4.7),
           "PENDIENTE DE\nVERIFICAR": (6.0, 4.7),
           "VÁLIDA": (10.4, 4.7), "INVÁLIDA:\nvuelve la anterior": (6.0, 1.0)}
for t, (x, y) in estados.items():
    a2.add_patch(FancyBboxPatch((x - 1.4, y - 0.55), 2.8, 1.1,
                                boxstyle="round,pad=0.05",
                                fc="0.88" if t == "VÁLIDA" else "white",
                                ec="black", lw=0.9))
    a2.text(x, y, t, ha="center", va="center", fontsize=7)


def fl(a, b, t, dx=0, dy=0):
    a2.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8,
                                 lw=0.8, color="black"))
    a2.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, t,
            ha="center", va="center", fontsize=6.8)


fl((3.0, 4.7), (4.6, 4.7), "otadata\n+ reinicio", dy=0.55)
fl((7.4, 4.7), (9.0, 4.7), "mark_app_valid\n(30 s con red)", dy=0.85)
fl((6.0, 4.1), (6.0, 1.6), "mark_app_invalid…\n(2 min sin red)\no reinicio "
   "inesperado", dx=1.9)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "41-ota.png"
fig.savefig(salida, dpi=300)
print(salida)
