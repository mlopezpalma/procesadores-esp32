"""Figura 33-tm1637: primera trama del TM1637 (orden de datos 0x40).

La traza sale del generador del libro (decodificadores/tm1637.py) a
100 kHz, el reloj del proyecto 33b: START, los 8 bits de 0x40 del
menos significativo al más (el 1 es el séptimo), el ACK del TM1637
en el noveno pulso y el STOP. Salida: png/33-tm1637.png.
"""
import tiempos
from decodificadores.tm1637 import senal_tm1637

F = 100e3
T = 1 / F
traza = senal_tm1637([b"\x40"], F, 8e6)
t_ini = T                                  # el START llega tras 1 periodo
t_bits = t_ini + T / 2                     # CLK baja: empiezan los bits
fases = [(t_ini - 0.25 * T, t_ini + 0.5 * T, "START", "DIO")]
for k in range(8):
    a = t_bits + k * T
    fases.append((a, a + T, f"b{k}", "DIO"))
a = t_bits + 8 * T
fases.append((a, a + T, "ACK", "DIO"))
fases.append((a + T, a + 2.2 * T, "STOP", "DIO"))
marcas = [(t_bits + 6 * T + 0.75 * T, "b6 = 1"),
          (t_bits + 8 * T + 0.75 * T, "TM1637 a 0")]
tiempos.dibujar(traza, ["CLK", "DIO"], "png/33-tm1637.png",
                t0=0.4 * T, t1=a + 2.6 * T, fases=fases, marcas=marcas,
                alto_canal=0.75)
