"""Figura 17-nrzi: un byte 0xFF tras el SYNC, codificado en NRZI con
relleno de bits, tal como lo genera decodificadores/usb_fs.py.

Fila de bits: lo que se quiere enviar; la «r» es el 0 de relleno que
el emisor inserta tras seis unos. Un 0 cambia el estado (J↔K) y un 1
lo mantiene. El relleno cuenta desde el último 1 del SYNC. Al final, EOP: dos bits de SE0 (D+ y D− a 0) y J.
"""
from tiempos import dibujar
from decodificadores.usb_fs import BAUDIOS, senal_usb_fs

FS = 16 * BAUDIOS
tb = 1 / BAUDIOS
tr = senal_usb_fs([bytes([0xFF])], FS, reposo_bits=2)
t0 = 2 * tb
# SYNC 8 bits; el relleno cuenta también el 1 final del SYNC, así que
# el 0 de relleno («r») llega tras cinco unos del dato
marcas = []
bits = "00000001" + "11111" + "r" + "111"
for k, b in enumerate(bits):
    marcas.append((t0 + (k + 0.5) * tb, b))
fases = [(t0, t0 + 7 * tb, "SYNC", "D+"),
         (t0 + 7 * tb, t0 + 13 * tb, "seis unos", "D+"),
         (t0 + 13 * tb, t0 + 14 * tb, "r", "D+"),
         (t0 + 17 * tb, t0 + 19 * tb, "EOP", "D+")]
dibujar(tr, ["D+", "D-"], "png/17-nrzi.png", t0=0, t1=t0 + 21 * tb,
        escala=1e9, unidad="ns", marcas=marcas, fases=fases,
        nombres={"D-": "D−"})
