"""Figura 14-formatos: la misma trama estéreo en Philips, MSB y PCM.

Muestras de 8 bits para que se lean los bits (en la práctica son de
16, 24 o 32): izquierda 0xA5 (1010 0101) y derecha 0x3C (0011 1100).
SD cambia en la bajada de BCLK y se lee en la subida. En Philips el
MSB llega un BCLK después del cambio de WS; en MSB llega a la vez;
en PCM, WS es un pulso de un BCLK y las dos ranuras van seguidas.
"""
from tiempos import dibujar, senal  # noqa: F401
from decodificadores import Traza
from decodificadores.i2s import senal_i2s

FS_AUDIO, BITS = 10000, 8
FS = FS_AUDIO * 2 * BITS * 16
izq, der = [-91, -91], [60, 60]          # 0xA5 y 0x3C con signo
tr = {f: senal_i2s([izq, der], BITS, FS_AUDIO, FS, formato=f)
      for f in ("philips", "msb", "pcm")}
n = min(t.n for t in tr.values())
canales = {"BCLK": tr["philips"].canales["BCLK"][:n]}
for f, t in tr.items():
    canales["WS_" + f] = t.canales["WS"][:n]
    canales["SD_" + f] = t.canales["SD"][:n]
traza = Traza(FS, canales)
tb = 1 / (FS_AUDIO * 2 * BITS)
t0 = 2 * tb                               # primer reloj
nombres = {"WS_philips": "WS Philips", "SD_philips": "SD Philips",
           "WS_msb": "WS MSB", "SD_msb": "SD MSB",
           "WS_pcm": "WS PCM", "SD_pcm": "SD PCM"}
dibujar(traza, list(canales), "png/14-formatos.png", t0=t0 - tb,
        t1=t0 + 18 * tb, nombres=nombres, alto_canal=0.5,
        fases=[(t0 + tb, t0 + 9 * tb, "izq. 0xA5", "SD_philips"),
               (t0 + 9 * tb, t0 + 17 * tb, "der. 0x3C", "SD_philips"),
               (t0, t0 + 8 * tb, "izq. 0xA5", "SD_msb"),
               (t0 + 8 * tb, t0 + 16 * tb, "der. 0x3C", "SD_msb"),
               (t0 + tb, t0 + 9 * tb, "ranura 0", "SD_pcm"),
               (t0 + 9 * tb, t0 + 17 * tb, "ranura 1", "SD_pcm")],
        marcas=[(t0, "WS cambia")])
