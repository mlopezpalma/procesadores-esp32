"""Figura 45-gatt: el perfil GATT del periférico 45b tal como lo ve
un cliente: servicios con sus características, propiedades y
descriptores (CCCD 0x2902 y descripción 0x2901). Los UUID son los
del firmware (src/main.cpp de 45b); los servicios 0x1800 (GAP) y
0x1801 (GATT) los añade NimBLE por su cuenta.
"""
import matplotlib.pyplot as plt

import tiempos

filas = [
    (0, "Servicio 0x1800 (Generic Access): nombre y apariencia"),
    (0, "Servicio 0x1801 (Generic Attribute)"),
    (0, "Servicio e0e50001-3478-… (propio del libro)"),
    (1, "Característica …0002 temperatura  [LEER | NOTIFICAR]"),
    (2, "valor: int16 LE, centésimas de °C"),
    (2, "descriptor 0x2902 CCCD (0x0001 = notificar)"),
    (2, "descriptor 0x2901 «Temperatura chip»"),
    (1, "Característica …0003 LED  [LEER | ESCRIBIR]"),
    (2, "valor: uint8, 0 o 1"),
    (1, "Característica …0004 relé  [LEER | ESCRIBIR]"),
    (2, "valor: uint8, 0 o 1"),
]
fig, ax = plt.subplots(figsize=(4.7, 2.6))
n = len(filas)
for i, (nivel, texto) in enumerate(filas):
    y = n - i
    x = 0.02 + 0.06 * nivel
    gris = ("0.15", "0.55", "0.88")[nivel]
    ax.add_patch(plt.Rectangle((x, y - 0.4), 0.02, 0.8, color=gris))
    ax.text(x + 0.035, y, texto, va="center", fontsize=7,
            fontweight="bold" if nivel == 0 else "normal")
    if nivel:
        ax.plot([x - 0.05, x - 0.05, x], [y + 0.5, y, y], color="0.4",
                lw=0.5)
ax.set_xlim(0, 1)
ax.set_ylim(0.3, n + 0.7)
ax.axis("off")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/45-gatt.png", dpi=300)
