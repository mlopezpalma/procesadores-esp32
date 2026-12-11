"""Figura 3.3 — IO MUX y matriz GPIO. Cada pin puede tomar una señal
de un periférico por el IO MUX (camino directo, pines fijos) o por la
matriz GPIO (cualquier señal a cualquier pin, con un pequeño retardo
añadido). Esquema genérico.
"""
from cajas_cap01_03 import GRIS, caja, flecha, guardar, lienzo

fig, ax = lienzo(4.7, 2.9)
senales = ["U1TXD", "U1RXD", "I2C SDA", "SPI2 CLK", "LEDC 0", "…"]
pines = ["GPIO4", "GPIO5", "GPIO6", "GPIO7", "…"]
y_s = [2.35 - k * 0.36 for k in range(len(senales))]
y_p = [2.25 - k * 0.4 for k in range(len(pines))]
caja(ax, 0.05, 0.25, 1.0, 2.4, "", relleno=GRIS)
ax.text(0.55, 2.72, "Periféricos", ha="center", fontweight="bold")
for y, s in zip(y_s, senales):
    caja(ax, 0.12, y - 0.13, 0.86, 0.26, s, tam=7)
# Matriz: rejilla de cruces
x0, x1 = 1.55, 3.05
ax.text((x0 + x1) / 2, 2.72, "Matriz GPIO", ha="center",
        fontweight="bold")
for y in y_s:
    ax.plot([0.98, x1], [y, y], color="0.6", lw=0.6)
for k, y in enumerate(y_p):
    x = x0 + 0.3 * k + 0.15
    ax.plot([x, x], [0.4, 2.5], color="0.6", lw=0.6)
    ax.plot([x, 3.65], [y, y], color="0.6", lw=0.6)
# conexiones elegidas: U1TXD→GPIO5, U1RXD→GPIO4, LEDC0→GPIO7
for (s, p) in ((0, 1), (1, 0), (4, 3)):
    x = x0 + 0.3 * p + 0.15
    ax.plot(x, y_s[s], "o", color="black", ms=4)
    ax.plot([0.98, x], [y_s[s], y_s[s]], color="black", lw=1.2)
    ax.plot([x, x], [y_s[s], y_p[p]], color="black", lw=1.2)
    ax.plot([x, 3.65], [y_p[p], y_p[p]], color="black", lw=1.2)
# IO MUX: camino directo
ax.plot([0.98, 1.2, 1.2, 3.65], [y_s[3], y_s[3], 0.12, 0.12],
        color="black", lw=1.2, ls="--")
ax.text(2.3, 0.17, "IO MUX: camino directo a un pin fijo",
        fontsize=7, ha="center", va="bottom")
for y, p in zip(y_p, pines):
    caja(ax, 3.65, y - 0.14, 0.9, 0.28, p, tam=7)
caja(ax, 3.65, 0.0, 0.9, 0.24, "pin fijo", tam=7)
ax.text(4.1, 2.6, "Pines", ha="center", fontweight="bold")
guardar(fig, "03-matriz-gpio.png")
