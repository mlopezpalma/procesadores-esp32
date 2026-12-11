"""Figura 12-modos: los cuatro modos SPI (CPOL/CPHA) con el mismo dato.

Cada modo se genera con senal_spi(); los flancos de captura se marcan
con líneas de puntos: «c» para CPHA = 0 (primer flanco de cada bit) y
«C» para CPHA = 1 (segundo flanco).
"""
from tiempos import dibujar, senal
from decodificadores import Traza

F = 1e6                       # reloj de 1 MHz: 1 µs por bit
FS = 64e6
DATO = bytes([0b1010_0000])   # se envían 4 bits: 1, 0, 1, 0
BITS = 4

trazas = [senal.senal_spi(DATO, None, F, FS, modo=m, bits=8,
                          cs_sube_tras_bits=BITS) for m in range(4)]
n = min(t.n for t in trazas)
canales = {"CS": trazas[0].canales["CS"][:n]}
for m, t in enumerate(trazas):
    canales[f"SCLK{m}"] = t.canales["SCLK"][:n]
canales["MOSI0"] = trazas[0].canales["MOSI"][:n]
canales["MOSI1"] = trazas[1].canales["MOSI"][:n]
traza = Traza(FS, canales)

h = 0.5 / F
t_cs = 2 * h                       # CS baja aquí
marcas = []
for k in range(BITS):
    marcas.append((t_cs + h + 2 * h * k, "c"))       # CPHA = 0
    marcas.append((t_cs + 2 * h + 2 * h * k, "C"))   # CPHA = 1
nombres = {"SCLK0": "SCLK modo 0", "SCLK1": "SCLK modo 1",
           "SCLK2": "SCLK modo 2", "SCLK3": "SCLK modo 3",
           "MOSI0": "MOSI CPHA=0", "MOSI1": "MOSI CPHA=1"}
dibujar(traza, list(canales), "png/12-modos.png", marcas=marcas,
        nombres=nombres, t0=0.0, t1=traza.duracion,
        fases=[(t_cs, t_cs + 2 * h, "bit 1", "MOSI0"),
               (t_cs + 2 * h, t_cs + 4 * h, "bit 0", "MOSI0"),
               (t_cs + h, t_cs + 3 * h, "bit 1", "MOSI1"),
               (t_cs + 3 * h, t_cs + 5 * h, "bit 0", "MOSI1")])
