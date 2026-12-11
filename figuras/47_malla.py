"""Figura 47-malla: topología en malla de una red Zigbee.

Un coordinador (C), routers (R) enchufados que se enlazan entre sí y
dispositivos finales (F), que solo hablan con su padre. Se marca una ruta de
varios saltos y la ruta alternativa cuando cae un router.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 3.0))
nodos = {
    "C": (0.0, 0.0, "coordinador"),
    "R1": (1.4, 0.8, "router"), "R2": (1.4, -0.8, "router"), "R3": (2.9, 0.2, "router"),
    "R4": (4.3, 0.9, "router"),
    "F1": (0.2, 1.3, "final"), "F2": (2.8, -1.2, "final"), "F3": (5.3, 0.1, "final"),
    "F4": (4.4, -0.7, "final"),
}
malla = [("C", "R1"), ("C", "R2"), ("R1", "R2"), ("R1", "R3"), ("R2", "R3"), ("R3", "R4"), ("R1", "R4")]
hijos = [("C", "F1"), ("R2", "F2"), ("R4", "F3"), ("R3", "F4")]
ruta = [("F3", "R4"), ("R4", "R3"), ("R3", "R1"), ("R1", "C")]
alternativa = [("R4", "R1")]


def linea(a, b, **kw):
    (x1, y1, _), (x2, y2, _) = nodos[a], nodos[b]
    ax.plot([x1, x2], [y1, y2], **kw)


for a, b in malla:
    linea(a, b, color="0.6", lw=0.8)
for a, b in hijos:
    linea(a, b, color="0.6", lw=0.8, ls=":")
for a, b in ruta:
    linea(a, b, color="black", lw=2.2)
for a, b in alternativa:
    linea(a, b, color="black", lw=1.2, ls="--")
estilo = {"coordinador": ("s", "black", "white"), "router": ("o", "0.55", "black"), "final": ("^", "white", "black")}
for n, (x, y, t) in nodos.items():
    mk, fondo, letra = estilo[t]
    ax.plot(x, y, marker=mk, ms=17, mfc=fondo, mec="black", zorder=3)
    ax.text(x, y - (0.03 if mk != "^" else 0.08), n, ha="center", va="center", color=letra, fontsize=7.5,
            weight="bold", zorder=4)
ax.text(5.3, 0.45, "sensor", ha="center", fontsize=7)
leyenda = [plt.Line2D([], [], marker="s", ls="", mfc="black", mec="black", ms=7, label="coordinador"),
           plt.Line2D([], [], marker="o", ls="", mfc="0.55", mec="black", ms=7, label="router"),
           plt.Line2D([], [], marker="^", ls="", mfc="white", mec="black", ms=7, label="final (hijo)"),
           plt.Line2D([], [], color="black", lw=2.2, label="ruta F3 → C"),
           plt.Line2D([], [], color="black", lw=1.2, ls="--", label="desvío si cae R3")]
ax.legend(handles=leyenda, loc="lower left", fontsize=7, frameon=False, ncol=2)
ax.set_xlim(-0.5, 5.9)
ax.set_ylim(-2.3, 1.7)
ax.set_axis_off()
fig.tight_layout()
salida = Path(__file__).parent / "png" / "47-malla.png"
fig.savefig(salida, dpi=300)
print(salida)
