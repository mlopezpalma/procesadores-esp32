"""Figura 18-bus-sdmmc: un byte por el bus SD de 4 bits. Cada flanco
de subida de CLK lleva medio byte (4 bits, uno por línea D0-D3) y el
bit más significativo va en D3. Antes de los datos, cada línea pone a
0 un bit de inicio. El byte 0xA5 tarda 2 ciclos en lugar de 8.
Reloj de 20 MHz (SDMMC_FREQ_DEFAULT). Lo dibuja tiempos.py.
"""
from tiempos import dibujar
from decodificadores import Traza
from decodificadores.senal import Cronograma

F = 20e6
h = 0.5 / F
cr = Cronograma({"CLK": 0, "D3": 1, "D2": 1, "D1": 1, "D0": 1})
NIBBLES = [None, 0xA, 0x5, 0x3, 0xC]     # inicio, 0xA5, 0x3C
cr.espera(2 * h)
for nib in NIBBLES:
    for k, linea in enumerate(("D3", "D2", "D1", "D0")):
        bit = 0 if nib is None else (nib >> (3 - k)) & 1
        cr.pon(linea, bit)
    cr.espera(h)
    cr.pon("CLK", 1)                  # la tarjeta lee en la subida
    cr.espera(h)
    cr.pon("CLK", 0)
for linea in ("D3", "D2", "D1", "D0"):
    cr.pon(linea, 1)
cr.espera(3 * h)
tr = cr.traza(400e6)
t0 = 2 * h
fases = [(t0, t0 + 2 * h, "inicio", "D3"),
         (t0 + 2 * h, t0 + 6 * h, "0xA5", "D3"),
         (t0 + 6 * h, t0 + 10 * h, "0x3C", "D3")]
marcas = [(t0 + (2 * k + 1) * h, "↑") for k in range(5)]
dibujar(tr, ["CLK", "D3", "D2", "D1", "D0"], "png/18-bus-sdmmc.png",
        escala=1e9, unidad="ns", fases=fases, marcas=marcas,
        alto_canal=0.45)
