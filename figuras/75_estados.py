"""Figura 74-estados: máquina de estados del comportamiento del robot 75a.

Los mismos estados y transiciones que comportamiento.h y python/robot/comportamiento.py.
El recuadro discontinuo agrupa los estados automáticos; desde cualquiera de ellos,
un vuelco, la batería baja o un sensor mudo llevan a FALLO, y «parar» a ESPERA.
La orden «auto» desde MANUAL (como desde ESPERA) no se dibuja para no cruzar flechas.
"""
from _mensajes import guardar  # noqa: F401
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

pos = {"ESPERA": (0.9, 3.0), "MANUAL": (0.9, 1.0), "BUSCA_LINEA": (3.6, 3.0),
       "SIGUE_LINEA": (6.3, 3.0), "OBSTACULO": (6.3, 1.1), "PERSONA": (3.6, 1.1),
       "FALLO": (6.3, 4.7)}
ROTULO = {"ESPERA": "espera", "MANUAL": "manual", "BUSCA_LINEA": "busca línea",
          "SIGUE_LINEA": "sigue línea", "OBSTACULO": "obstáculo", "PERSONA": "persona",
          "FALLO": "fallo"}
W, H = 1.55, 0.55
fig, ax = plt.subplots(figsize=(4.7, 3.4))
ax.add_patch(Rectangle((2.6, 0.6), 4.65, 2.95, fill=False, ls="--", lw=0.7))
ax.text(2.65, 3.5, "automático", fontsize=7, va="top", style="italic")
for nombre, (x, y) in pos.items():
    ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle="round,pad=0,rounding_size=0.08",
                                fc="0.85" if nombre == "FALLO" else "white", ec="black", lw=0.9))
    ax.text(x, y, ROTULO[nombre], ha="center", va="center", fontsize=7.5)


def borde(c, hacia, desp):
    """Punto del borde de la caja c en la dirección de «hacia» (desplazado desp a lo ancho)."""
    (cx, cy), (hx, hy) = c, hacia
    dx, dy = hx - cx, hy - cy
    if abs(dx) * H > abs(dy) * W:
        return cx + W / 2 * (1 if dx > 0 else -1), cy + desp
    return cx + desp, cy + H / 2 * (1 if dy > 0 else -1)


def flecha(a, b, texto, curva=0.0, dx=0.0, dy=0.0, desp=0.0):
    xa, ya = borde(pos[a], pos[b], desp)
    xb, yb = borde(pos[b], pos[a], desp)
    ax.annotate("", xy=(xb, yb), xytext=(xa, ya),
                arrowprops=dict(arrowstyle="-|>", lw=0.8, color="black", shrinkA=0, shrinkB=0,
                                connectionstyle=f"arc3,rad={curva}", mutation_scale=7))
    ax.text((xa + xb) / 2 + dx, (ya + yb) / 2 + dy, texto, ha="center", va="center", fontsize=7,
            bbox=dict(fc="white", ec="none", pad=0.5))


flecha("ESPERA", "BUSCA_LINEA", "auto", dy=0.17, desp=0.1)
flecha("BUSCA_LINEA", "ESPERA", "4 s sin línea", dy=-0.17, desp=-0.1)
flecha("ESPERA", "MANUAL", "manual", dx=-0.45, desp=-0.25)
flecha("MANUAL", "ESPERA", "parar", dx=0.42, desp=0.25)
flecha("BUSCA_LINEA", "SIGUE_LINEA", "línea vista", dy=0.17, desp=0.1)
flecha("SIGUE_LINEA", "BUSCA_LINEA", "línea perdida", dy=-0.17, desp=-0.1)
flecha("SIGUE_LINEA", "OBSTACULO", "láser\n< 15 cm", dx=0.45, desp=0.25)
flecha("OBSTACULO", "BUSCA_LINEA", "libre 1 s", dx=0.25, dy=-0.15)
flecha("BUSCA_LINEA", "PERSONA", "radar\n< 1 m", dx=-0.5, desp=-0.3)
flecha("PERSONA", "BUSCA_LINEA", "2 s\nsin nadie", dx=-0.05, desp=0.3)
flecha("SIGUE_LINEA", "FALLO", "vuelco, batería\no sensor mudo", dx=-1.0)
flecha("FALLO", "ESPERA", "rearmar", curva=0.2, dy=0.3)
ax.set_xlim(0, 7.4)
ax.set_ylim(0.4, 5.2)
ax.axis("off")
fig.tight_layout()
guardar(fig, "75-estados.png")
