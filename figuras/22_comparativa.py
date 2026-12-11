"""Figura 22-comparativa: alcance máximo y campo de visión de los
sensores del capítulo, según sus hojas de datos: HC-SR04 (4 m, 15°),
VL53L0X (2 m, 25°), VL53L1X (4 m, 27°), HC-SR501 (7 m, 110°),
LD2410 (6 m, ±60° = 120°) y LD2450 (6 m, ±60° = 120°). El
RCWL-0516 no tiene hoja de datos del fabricante y no se dibuja.
"""
import matplotlib.pyplot as plt

import tiempos

datos = [("HC-SR04", 4, 15, "o"), ("VL53L0X", 2, 25, "s"),
         ("VL53L1X", 4, 27, "D"), ("HC-SR501 (PIR)", 7, 110, "^"),
         ("LD2410", 6, 120, "v"), ("LD2450", 6, 120, "P")]
fig, ax = plt.subplots(figsize=(4.7, 2.5))
for nom, r, fov, m in datos:
    ax.plot(fov, r, m, color="black", ms=5, mfc="0.7")
    dx, dy, ha = {"LD2450": (4, -0.45, "left"),
                  "HC-SR04": (-3, 0.25, "right")}.get(nom, (4, 0.15,
                                                            "left"))
    ax.text(fov + dx, r + dy, nom, fontsize=7, ha=ha)
ax.set_xlabel("campo de visión (°)")
ax.set_ylabel("alcance máximo (m)")
ax.set_xlim(-10, 150)
ax.set_ylim(0, 8)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/22-comparativa.png", dpi=300)
