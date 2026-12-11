"""Figura 17-enumeracion: los pasos con los que el host conoce un
dispositivo recién enchufado (USB 2.0, capítulo 9). Cada flecha es una
transferencia de control por el endpoint 0.
"""
import matplotlib.pyplot as plt

import tiempos

PASOS = [
    ("→", "con VBUS, su pull-up de 1,5 kΩ sube D+: «soy full speed»"),
    ("←", "reinicio del bus (SE0 ≥ 10 ms); queda en la dirección 0"),
    ("←", "GET_DESCRIPTOR(dispositivo) a la dirección 0"),
    ("→", "18 B: VID, PID, clase, tamaño de EP0..."),
    ("←", "SET_ADDRESS(n): desde aquí, dirección n"),
    ("←", "GET_DESCRIPTOR(configuración, interfaces, endpoints)"),
    ("→", "descriptores: CDC-ACM + JTAG, endpoints IN/OUT"),
    ("←", "GET_DESCRIPTOR(cadenas): fabricante, producto, serie"),
    ("←", "SET_CONFIGURATION(1): el dispositivo queda listo"),
    ("·", "el SO carga el controlador por VID:PID o por clase"),
]
fig, ax = plt.subplots(figsize=(4.7, 3.6))
n = len(PASOS)
ax.set_xlim(0, 10)
ax.set_ylim(-0.5, n + 0.8)
ax.axis("off")
xh, xd = 1.0, 9.0
for x, nombre in ((xh, "HOST"), (xd, "DISPOSITIVO")):
    ax.text(x, n + 0.4, nombre, ha="center", fontsize=7.5,
            weight="bold")
    ax.plot([x, x], [-0.3, n], color="black", lw=0.8)
for k, (sentido, texto) in enumerate(PASOS):
    y = n - 0.6 - k
    if sentido == "·":
        ax.add_patch(plt.Rectangle((xh - 0.6, y - 0.3), 1.2, 0.6,
                                   color=tiempos.GRIS_CLARO, lw=0))
        ax.text(xh + 0.8, y, texto, fontsize=7, va="center")
        continue
    a, b = (xd, xh) if sentido == "→" else (xh, xd)
    ax.annotate("", (b, y - 0.18), (a, y - 0.18),
                arrowprops=dict(arrowstyle="->", lw=0.7,
                                color="black" if sentido == "←"
                                else "0.4"))
    ax.text(5.0, y + 0.08, texto, ha="center", fontsize=7)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/17-enumeracion.png", dpi=300)
