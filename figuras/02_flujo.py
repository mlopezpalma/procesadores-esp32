"""Figura 2.1 — Del código fuente al chip: qué hace PlatformIO en cada
paso de «Build», «Upload» y «Monitor».
"""
from cajas_cap01_03 import GRIS, caja, flecha, guardar, lienzo

fig, ax = lienzo(4.7, 2.95)
pasos = [
    ("platformio.ini\n+ src/*.cpp", "white"),
    ("Compilador\n(gcc Xtensa\no RISC-V)", GRIS),
    ("Enlazador\n+ núcleo 3.3.13\n+ bibliotecas", GRIS),
    ("firmware.bin\n(+ bootloader\ny particiones)", "white"),
]
w, h, y = 0.98, 0.72, 1.85
for k, (t, r) in enumerate(pasos):
    x = 0.1 + k * 1.15
    caja(ax, x, y, w, h, t, relleno=r, tam=7)
    if k:
        flecha(ax, x - 0.17, y + h / 2, x, y + h / 2)
ax.text(2.35, 2.75, "Build (pio run): en el PC", ha="center",
        fontweight="bold", fontsize=7.5)
# Upload
caja(ax, 3.55, 0.75, 0.98, 0.62, "esptool\nescribe la\nflash", tam=7,
     relleno=GRIS)
flecha(ax, 4.04, y, 4.04, 1.37)
caja(ax, 1.9, 0.75, 1.3, 0.62, "Placa ESP32\n(USB: puerto\nserie o JTAG)",
     tam=7)
flecha(ax, 3.55, 1.06, 3.2, 1.06)
ax.text(3.95, 1.6, "Upload\n(pio run -t upload)", ha="right",
        fontsize=7, va="center")
# Monitor
caja(ax, 0.1, 0.75, 1.3, 0.62, "Monitor serie\n(filtros: time,\ndecodificador)",
     tam=7, relleno=GRIS)
flecha(ax, 1.9, 1.06, 1.4, 1.06)
ax.text(0.75, 0.55, "Monitor (pio device monitor)", ha="center",
        fontsize=7)
caja(ax, 1.75, 0.05, 1.6, 0.45, "Depurador:\nOpenOCD + gdb", tam=7,
     estilo="--")
flecha(ax, 2.55, 0.5, 2.55, 0.75, doble=True)
guardar(fig, "02-flujo-pio.png")
