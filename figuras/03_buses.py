"""Figura 3.2 — Jerarquía de buses de un ESP32 típico: la CPU llega a
la SRAM por un bus rápido, a la flash a través de la caché y la MMU,
y a los periféricos por un puente hacia el bus de periféricos (APB).
El DMA mueve datos entre periféricos y SRAM sin pasar por la CPU.
Esquema genérico: los detalles de cada variante están en su TRM.
"""
from cajas_cap01_03 import GRIS, GRIS_OSCURO, caja, flecha, guardar, lienzo

fig, ax = lienzo(4.7, 3.6)
# CPU y cachés
caja(ax, 0.1, 2.75, 1.3, 0.6, "CPU\n(1 o 2 núcleos)", relleno=GRIS,
     negrita=True, tam=7.5)
caja(ax, 1.75, 2.75, 1.05, 0.6, "Caché de\ninstrucciones\ny de datos",
     tam=7)
caja(ax, 3.15, 2.75, 1.45, 0.6, "MMU + controlador\nSPI0/1 → flash\ny PSRAM",
     tam=7)
flecha(ax, 1.4, 3.05, 1.75, 3.05, doble=True)
flecha(ax, 2.8, 3.05, 3.15, 3.05, doble=True)
ax.text(2.97, 3.42, "lento: QSPI/OSPI", ha="center", fontsize=7)
# Bus del sistema
caja(ax, 0.1, 2.05, 4.5, 0.3, "Bus del sistema (AHB): CPU, "
     "memorias internas y DMA", relleno=GRIS, tam=7)
flecha(ax, 0.75, 2.75, 0.75, 2.35, doble=True)
caja(ax, 0.1, 1.25, 1.05, 0.5, "SRAM interna", tam=7)
caja(ax, 1.3, 1.25, 0.95, 0.5, "DMA\n(GDMA)", relleno=GRIS, tam=7)
caja(ax, 2.4, 1.25, 0.8, 0.5, "ROM", tam=7)
caja(ax, 3.3, 1.25, 1.3, 0.5, "Puente\nAHB → APB", tam=7)
for x in (0.625, 1.95, 2.8, 3.95):
    flecha(ax, x, 2.05, x, 1.75, doble=True)
# Bus de periféricos
caja(ax, 0.1, 0.65, 4.5, 0.3, "Bus de periféricos (APB): registros de "
     "configuración y datos", relleno=GRIS, tam=7)
flecha(ax, 3.95, 1.25, 3.95, 0.95, doble=True)
per = ["GPIO", "SPI2", "I2S", "UART", "I2C", "LEDC", "ADC"]
for k, n in enumerate(per):
    x = 0.1 + k * 0.645
    caja(ax, x, 0.05, 0.58, 0.35, n, tam=7)
    flecha(ax, x + 0.29, 0.65, x + 0.29, 0.4, doble=True)
# Camino del DMA: periférico ↔ SRAM sin la CPU
flecha(ax, 1.5, 1.25, 1.5, 0.4, color=GRIS_OSCURO, trazo=1.4)
flecha(ax, 1.3, 1.5, 1.15, 1.5, color=GRIS_OSCURO, trazo=1.4)
ax.text(1.56, 1.1, "datos sin pasar por la CPU", fontsize=7,
        color="0.3", va="center")
guardar(fig, "03-jerarquia-buses.png")
