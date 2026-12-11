"""Figura 28.1 — Trama DShot600 del valor 1046 sin telemetría (0x82C6), con los tiempos truncados a ticks
de 125 ns como hace DShotRMT 0.9.5 sobre el RMT (bit de 1,625 µs, «1» = 1,25 µs en alto, «0» = 0,625 µs).
La señal sale del generador del decodificador del libro (python/decodificadores/dshot.py).
Salida: png/28-trama-dshot.png.
"""
from tiempos import dibujar
from decodificadores.dshot import senal_dshot, tiempos, trama

bit, t1, t0 = (x * 1e-6 for x in tiempos(600, tick_us=0.125))
pausa = 2e-6
tr = senal_dshot([trama(1046)], 600, 64e6, pausa_us=2.0, tick_us=0.125)
fases = [(pausa, pausa + 11 * bit, "acelerador: 11 bits = 1046", "DSHOT"),
         (pausa + 11 * bit, pausa + 12 * bit, "T", "DSHOT"),
         (pausa + 12 * bit, pausa + 16 * bit, "CRC = 6", "DSHOT")]
bits = f"{trama(1046):016b}"
marcas = [(pausa + (k + 0.5) * bit, bits[k]) for k in range(16)]
dibujar(tr, ["DSHOT"], "png/28-trama-dshot.png", t0=0, t1=pausa + 16 * bit + 2e-6,
        fases=fases, marcas=marcas, alto_canal=0.9)
print("png/28-trama-dshot.png")
