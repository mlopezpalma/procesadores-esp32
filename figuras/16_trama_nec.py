"""Figura 16-trama-nec: trama NEC completa y código de repetición, tal
como sale del receptor TSOP (activo a 0). Señal generada con
decodificadores/nec.py: dirección 0x00, orden 0x45.
"""
from tiempos import dibujar, senal  # noqa: F401
from decodificadores.nec import senal_nec

FS = 50e3
tr = senal_nec([(0x00, 0x45)], FS, repeticiones=1)
t0 = 5e-3                           # la trama empieza aquí
c = t0 + 13.5e-3                    # fin de la cabecera
fases = [(t0, c, "cabecera", "IR"),
         (c, c + 26.96e-3, "dir. + ~dir.", "IR"),
         (c + 26.96e-3, c + 53.92e-3, "orden + ~orden", "IR"),
         (t0 + 110e-3, t0 + 121.8e-3, "repet.", "IR")]
dibujar(tr, ["IR"], "png/16-trama-nec.png", t0=0.0, t1=130e-3,
        escala=1e3, unidad="ms", fases=fases, alto_canal=1.0,
        nombres={"IR": "salida TSOP"},
        marcas=[(t0, "inicio"), (t0 + 110e-3, "+110 ms")])
