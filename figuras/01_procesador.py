"""Figura 1.1 — Las piezas de un procesador digital (microcontrolador).

CPU, memorias, bus interno, periféricos, reloj y energía. Es un
esquema genérico: no representa a una variante concreta.
"""
from cajas_cap01_03 import GRIS, caja, flecha, guardar, lienzo

fig, ax = lienzo(4.7, 3.0)
# CPU
caja(ax, 0.15, 1.75, 1.45, 1.1, "", relleno=GRIS)
ax.text(0.875, 2.7, "CPU", ha="center", fontweight="bold")
caja(ax, 0.25, 2.05, 0.6, 0.45, "Unidad de\ncontrol", tam=7)
caja(ax, 0.92, 2.05, 0.6, 0.45, "ALU", tam=7)
caja(ax, 0.25, 1.82, 1.27, 0.18, "Registros", tam=7)
# Memorias
caja(ax, 1.95, 2.2, 0.75, 0.65, "ROM\n(arranque)", tam=7)
caja(ax, 2.8, 2.2, 0.75, 0.65, "SRAM\n(datos y\nprograma)", tam=7)
caja(ax, 3.65, 2.2, 0.9, 0.65, "Flash\n(programa)", tam=7, estilo="--")
# Bus
caja(ax, 0.15, 1.3, 4.4, 0.25, "Bus interno: direcciones, datos y control",
     relleno=GRIS, tam=7)
flecha(ax, 0.875, 1.75, 0.875, 1.55, doble=True)
for x in (2.325, 3.175, 4.1):
    flecha(ax, x, 2.2, x, 1.55, doble=True)
# Periféricos
nombres = ["GPIO", "UART", "I2C\nSPI", "ADC", "Tempo-\nrizador", "Radio"]
for k, n in enumerate(nombres):
    x = 0.15 + k * 0.74
    caja(ax, x, 0.6, 0.66, 0.45, n, tam=7)
    flecha(ax, x + 0.33, 1.3, x + 0.33, 1.05, doble=True)
# Reloj y energía: llegan a todos los bloques
caja(ax, 0.15, 0.05, 2.1, 0.36, "Reloj: cristal + PLL → todos los bloques",
     relleno=GRIS, tam=7)
caja(ax, 2.45, 0.05, 2.1, 0.36, "Energía: reguladores y modos de sueño",
     relleno=GRIS, tam=7)
guardar(fig, "01-procesador.png")
