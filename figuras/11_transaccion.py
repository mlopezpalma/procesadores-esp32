"""Figura 11-transaccion: lectura de un registro I2C completa.

Escribe el número de registro (0x75) en el dispositivo 0x68 y, tras
un START repetido, lee un byte (0x68) y termina con NACK y STOP.
La traza sale del generador del libro y las fases, del decodificador.
"""
from tiempos import dibujar, senal
from decodificadores import DecodificadorI2C

F = 100e3
T = 1 / F
traza = senal.senal_i2c(
    [senal.TransaccionI2C(0x68, b"\x75", b"\x68")], F, 4e6)
eventos = DecodificadorI2C().decodificar(traza)

fases = []
rotulo = {"start": "S", "start-repetido": "Sr", "stop": "P"}
for e in eventos:
    if e.tipo in rotulo:
        fases.append((e.inicio - T / 4, e.inicio + T / 4,
                      rotulo[e.tipo], "SDA"))
    elif e.tipo in ("direccion", "dato"):
        a = e.inicio - T / 2          # 8 bits de dato
        b = e.inicio + 7.5 * T
        if e.tipo == "direccion":
            txt = f"0x{e.valor:02X} {e.extra['rw']}"
        else:
            txt = f"0x{e.valor:02X}"
        fases.append((a, b, txt, "SDA"))
        fases.append((b, b + T, "A" if e.extra["ack"] else "N", "SDA"))

dibujar(traza, ["SCL", "SDA"], "png/11-transaccion.png",
        fases=fases, t1=traza.duracion - T / 2)
