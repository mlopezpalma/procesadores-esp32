"""Mando del brazo robótico desde el PC por el puerto serie (capítulo 31).

Protocolo de texto, una orden por línea (el mismo que entienden 31a y 31b):
    p X Y Z T     lleva la punta a (X, Y, Z) mm en línea recta en T ms
    j A B C T     lleva las articulaciones a A, B, C grados en T ms
    ?             pide el estado
Respuestas de la placa:
    ok A B C            orden aceptada (ángulos de destino, grados)
    fin X Y Z           movimiento terminado (posición de la punta, mm)
    error MOTIVO        orden rechazada (por ejemplo, «error inalcanzable»)
    estado X Y Z A B C

Uso (desde repo/python):
    python -m robot.mando_brazo --simular                     # sin placa
    python -m robot.mando_brazo --puerto /dev/ttyUSB0 --cuadrado 40
"""
from __future__ import annotations

import argparse
import math
import sys

from .brazo import BRAZO_EJEMPLO, Inalcanzable, directa, inversa


class EspSimulado:
    """Se comporta como la placa: lee órdenes y responde con brazo.py.
    Tiene write() y readline() como un serial.Serial."""

    def __init__(self):
        self.q = (0.0, math.radians(90), math.radians(-90))
        self.salida: list[bytes] = [b"# brazo listo\n"]

    def write(self, datos: bytes) -> int:
        for linea in datos.decode().splitlines():
            self._orden(linea.split())
        return len(datos)

    def readline(self) -> bytes:
        return self.salida.pop(0) if self.salida else b""

    def _responder(self, texto: str) -> None:
        self.salida.append((texto + "\n").encode())

    def _orden(self, partes: list[str]) -> None:
        if not partes:
            return
        try:
            if partes[0] == "p" and len(partes) == 5:
                x, y, z = (float(v) / 1000 for v in partes[1:4])
                q = inversa((x, y, z))
            elif partes[0] == "j" and len(partes) == 5:
                q = tuple(math.radians(float(v)) for v in partes[1:4])
                inversa(directa(q))      # comprueba límites
            elif partes[0] == "?":
                p = directa(self.q)
                self._responder("estado " + " ".join(f"{v * 1000:.1f}" for v in p) + " "
                                + " ".join(f"{math.degrees(v):.1f}" for v in self.q))
                return
            else:
                self._responder("error orden")
                return
        except Inalcanzable:
            self._responder("error inalcanzable")
            return
        except ValueError:
            self._responder("error numero")
            return
        self._responder("ok " + " ".join(f"{math.degrees(v):.1f}" for v in q))
        self.q = q
        self._responder("fin " + " ".join(f"{v * 1000:.1f}" for v in directa(q)))


class Mando:
    """Manda órdenes a la placa y espera sus respuestas."""

    def __init__(self, puerto):
        self.puerto = puerto

    def _leer(self, max_lineas: int = 5) -> str:
        for _ in range(max_lineas):
            crudo = self.puerto.readline()
            linea = crudo.decode(errors="replace").strip()
            if linea and not linea.startswith("#"):
                return linea
        raise TimeoutError("la placa no responde")

    def orden(self, texto: str) -> list[str]:
        """Manda una orden y lee hasta «fin», «error» o «estado»."""
        self.puerto.write((texto + "\n").encode())
        respuestas = []
        while True:
            r = self._leer()
            respuestas.append(r)
            if r.startswith(("fin", "error", "estado")):
                return respuestas

    def punta(self, x: float, y: float, z: float,
              t_ms: int = 1000) -> list[str]:
        """Punta a (x, y, z) mm en línea recta en t_ms."""
        return self.orden(f"p {x:.1f} {y:.1f} {z:.1f} {t_ms}")

    def articulaciones(self, a: float, b: float, c: float,
                       t_ms: int = 1000) -> list[str]:
        """Articulaciones a (a, b, c) grados en t_ms."""
        return self.orden(f"j {a:.1f} {b:.1f} {c:.1f} {t_ms}")


def cuadrado(lado: float, centro=(150.0, 0.0, 60.0)):
    """Esquinas de un cuadrado horizontal y vuelta a la primera."""
    cx, cy, z = centro
    m = lado / 2
    esquinas = [(cx - m, cy - m, z), (cx + m, cy - m, z),
                (cx + m, cy + m, z), (cx - m, cy + m, z)]
    return esquinas + esquinas[:1]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--puerto", help="puerto serie de la placa (COM5, /dev/ttyUSB0…)")
    ap.add_argument("--simular", action="store_true", help="sin placa: responde brazo.py")
    ap.add_argument("--cuadrado", type=float, default=40.0, help="lado del cuadrado en mm")
    ap.add_argument("--tiempo", type=int, default=800, help="ms por tramo")
    a = ap.parse_args(argv)
    if a.simular or not a.puerto:
        puerto = EspSimulado()
    else:
        import serial  # pyserial
        puerto = serial.Serial(a.puerto, 115200, timeout=3)
    mando = Mando(puerto)
    for x, y, z in cuadrado(a.cuadrado):
        for r in mando.punta(x, y, z, a.tiempo):
            print(r)
    print(mando.orden("?")[-1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
