"""Figura 11-estiramiento: el esclavo retiene SCL a 0 (clock
stretching) antes de dar su ACK; el maestro espera a que SCL suba.
"""
from tiempos import dibujar, senal
from decodificadores import DecodificadorI2C

F = 100e3
T = 1 / F
traza = senal.senal_i2c([senal.TransaccionI2C(0x40, b"\xAA")], F,
                        4e6, estiramiento=30e-6)
ev = DecodificadorI2C().decodificar(traza)
est = [e for e in ev if e.tipo == "estiramiento"]
fases = [(e.inicio, e.fin, f"SCL retenido {e.extra['us']:.0f} µs",
          "SCL") for e in est[:1]]
dibujar(traza, ["SCL", "SDA"], "png/11-estiramiento.png",
        fases=fases, t0=0, t1=est[0].fin + 2.5 * T)
