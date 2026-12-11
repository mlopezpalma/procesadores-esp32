"""Figura 35-dma: una imagen de 240 x 320 por franjas de 240 x 40.

Modelo del capítulo (calculos/cap35.py): dibujar una franja cuesta 2 ms
de CPU (supuesto) y enviarla a 40 MHz, 3,84 ms. Sin DMA, la CPU dibuja
y después espera al envío. Con DMA y dos búferes, la CPU dibuja la
franja siguiente mientras el DMA envía la anterior.
Salida: png/35-dma.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
COMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
TD, TX, N = 2.0, 19200 * 8 / 40e6 * 1e3, 8
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 2.5), sharex=True)


def fila(ax, y, tramos, gris, texto=None):
    ax.broken_barh(tramos, (y, 0.7), color=gris, lw=0.3, edgecolor="black")


# sin DMA: dibujar, enviar, dibujar, enviar...
cpu, spi, t = [], [], 0.0
for k in range(N):
    cpu.append((t, TD)); t += TD
    spi.append((t, TX)); t += TX
fila(a1, 1, cpu, "0.85"); fila(a1, 0, spi, "0.4")
a1.set_title(f"Sin DMA: {t:.1f} ms por imagen".replace(".", ","),
             fontsize=7.5)
# con DMA y doble búfer
cpu, spi, t_cpu, t_spi = [], [], 0.0, 0.0
for k in range(N):
    cpu.append((t_cpu, TD))
    ini = max(t_cpu + TD, t_spi)          # el DMA espera a la franja...
    spi.append((ini, TX))                 # ...y al envío anterior
    t_spi = ini + TX
    t_cpu = max(t_cpu + TD, ini)          # el búfer libre es el otro
fila(a2, 1, cpu, "0.85"); fila(a2, 0, spi, "0.4")
a2.set_title(f"Con DMA y doble búfer: {t_spi:.1f} ms por imagen"
             .replace(".", ","), fontsize=7.5)
for a in (a1, a2):
    a.set_yticks([0.35, 1.35])
    a.set_yticklabels(["SPI (DMA)", "CPU dibuja"])
    a.set_ylim(-0.2, 1.9)
    for lado in ("right", "top"):
        a.spines[lado].set_visible(False)
a2.set_xlabel("tiempo (ms)")
for _a in fig.axes:
    _a.xaxis.set_major_formatter(COMA)
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png/35-dma.png", dpi=300)
