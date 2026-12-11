"""Figura 18-trama-ethernet: los campos de una trama Ethernet II tal
como viaja por el cable (IEEE 802.3), con su tamaño en bytes. Debajo,
lo que ocupa una carga TCP/IPv4 dentro del campo de datos.
"""
import matplotlib.pyplot as plt

import tiempos

CAMPOS = [("preámbulo", 7), ("SFD", 1), ("destino", 6), ("origen", 6),
          ("tipo", 2), ("datos", 46 + 1454), ("FCS", 4), ("hueco", 12)]
# anchura de dibujo: el campo de datos se comprime para que quepa
ANCHO = {"preámbulo": 3.4, "SFD": 1.6, "destino": 2.5, "origen": 2.5,
         "tipo": 1.8, "datos": 9.5, "FCS": 1.8, "hueco": 2.4}
fig, ax = plt.subplots(figsize=(4.7, 1.9))
x = 0.0
pos = {}
for nombre, n in CAMPOS:
    w = ANCHO[nombre]
    gris = tiempos.GRIS_CLARO if nombre in ("preámbulo", "SFD",
                                            "hueco") else "1.0"
    ax.add_patch(plt.Rectangle((x, 1.2), w, 1.0, fc=gris, ec="black",
                               lw=0.7))
    texto = f"{nombre}\n{n} B" if nombre != "datos" else \
        "datos\n46-1500 B"
    ax.text(x + w / 2, 1.7, texto, ha="center", va="center", fontsize=7)
    pos[nombre] = (x, w)
    x += w
total = x
# dentro de los datos: IPv4 + TCP + carga
x0, w0 = pos["datos"]
for k, (nombre, frac) in enumerate((("IPv4\n20 B", 0.25),
                                    ("TCP\n20 B", 0.25),
                                    ("carga\n≤ 1460 B", 0.50))):
    ax.add_patch(plt.Rectangle((x0, 0.0), w0 * frac, 0.8, fc="1.0",
                               ec="black", lw=0.6))
    ax.text(x0 + w0 * frac / 2, 0.4, nombre, ha="center", va="center",
            fontsize=7)
    x0 += w0 * frac
ax.plot([pos["datos"][0], pos["datos"][0]], [0.8, 1.2], color="0.4",
        lw=0.6, ls=":")
ax.plot([x0, x0], [0.8, 1.2], color="0.4", lw=0.6, ls=":")
ax.annotate("", (0, 2.45), (pos["destino"][0], 2.45),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(pos["destino"][0] / 2, 2.55, "sincronismo", ha="center",
        fontsize=7)
ax.annotate("", (pos["destino"][0], 2.45),
            (pos["hueco"][0], 2.45),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text((pos["destino"][0] + pos["hueco"][0]) / 2, 2.55,
        "trama: 64-1518 B (lo que cuenta la MAC)", ha="center",
        fontsize=7)
ax.set_xlim(-0.2, total + 0.2)
ax.set_ylim(-0.1, 2.9)
ax.axis("off")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/18-trama-ethernet.png", dpi=300)
