"""Calibración de una pantalla táctil resistiva con tres puntos (capítulo 36).

El panel da coordenadas «crudas» (xr, yr) del ADC del XPT2046, de 0 a 4095.
La pantalla quiere píxeles (xs, ys). Si el panel está algo girado, escalado y
desplazado respecto al LCD, la relación es una transformación afín:

    xs = a·xr + b·yr + c
    ys = d·xr + e·yr + f

Seis incógnitas: con tres puntos tocados (que no estén en línea) salen dos
sistemas de 3 × 3. Con más puntos se ajusta por mínimos cuadrados.
Las fórmulas de Cramer de afin_tres_puntos() son las mismas que usa el
programa del ESP32 (proyectos/36a-cyd-resistiva/src/calibracion.h).

Uso desde la terminal (lee las líneas «CAL i xs ys xr yr» que imprime el ESP32):
    python -m tactil.calibracion captura.txt
    python -m tactil.calibracion --puerto /dev/ttyUSB0      # necesita pyserial
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Afin:
    a: float
    b: float
    c: float
    d: float
    e: float
    f: float

    def aplicar(self, xr: float, yr: float) -> tuple[float, float]:
        return (self.a * xr + self.b * yr + self.c, self.d * xr + self.e * yr + self.f)

    def linea_c(self) -> str:
        """Inicializador C para pegar en el programa: {a, b, c, d, e, f}."""
        return "{" + ", ".join(f"{v:.6g}f" for v in (self.a, self.b, self.c, self.d, self.e, self.f)) + "}"


def puntos_objetivo(ancho: int, alto: int) -> list[tuple[int, int]]:
    """Las tres cruces del programa: lejos entre sí y sin estar en línea (10 %, 50 % y 90 %)."""
    return [(round(0.1 * ancho), round(0.1 * alto)),
            (round(0.9 * ancho), round(0.5 * alto)),
            (round(0.5 * ancho), round(0.9 * alto))]


def determinante(crudos) -> float:
    (x1, y1), (x2, y2), (x3, y3) = crudos
    return x1 * (y2 - y3) - x2 * (y1 - y3) + x3 * (y1 - y2)


def afin_tres_puntos(crudos, pantalla, det_min: float = 1.0) -> Afin:
    """Resuelve los dos sistemas 3 × 3 por la regla de Cramer.

    crudos = [(xr1, yr1), (xr2, yr2), (xr3, yr3)]
    pantalla = [(xs1, ys1), (xs2, ys2), (xs3, ys3)]
    Si los tres puntos crudos están casi en línea, el determinante es ~0
    y no hay solución: ValueError (en el ESP32, la función da false).
    """
    (x1, y1), (x2, y2), (x3, y3) = [tuple(map(float, p))
                                    for p in crudos]
    (u1, v1), (u2, v2), (u3, v3) = [tuple(map(float, p))
                                    for p in pantalla]
    det = determinante(((x1, y1), (x2, y2), (x3, y3)))
    if abs(det) < det_min:
        raise ValueError(f"puntos casi alineados (det {det:.3g})")

    def resolver(s1, s2, s3):
        p = (s1 * (y2 - y3) - s2 * (y1 - y3) + s3 * (y1 - y2)) / det
        q = (x1 * (s2 - s3) - x2 * (s1 - s3) + x3 * (s1 - s2)) / det
        r = (x1 * (y2 * s3 - y3 * s2) - x2 * (y1 * s3 - y3 * s1)
             + x3 * (y1 * s2 - y2 * s1)) / det
        return p, q, r

    a, b, c = resolver(u1, u2, u3)
    d, e, f = resolver(v1, v2, v3)
    return Afin(a, b, c, d, e, f)


def afin_minimos_cuadrados(crudos, pantalla) -> Afin:
    """Con N ≥ 3 puntos: minimiza la suma de errores al cuadrado (numpy.linalg.lstsq)."""
    m = np.array([[x, y, 1.0] for x, y in crudos])
    s = np.array(pantalla, dtype=float)
    (a, b, c), *_ = np.linalg.lstsq(m, s[:, 0], rcond=None)
    (d, e, f), *_ = np.linalg.lstsq(m, s[:, 1], rcond=None)
    return Afin(*(float(v) for v in (a, b, c, d, e, f)))


def error_rms(coef: Afin, crudos, pantalla) -> float:
    """Error cuadrático medio, en píxeles, entre lo que predice coef y lo esperado."""
    e2 = [(coef.aplicar(*r)[0] - s[0]) ** 2 + (coef.aplicar(*r)[1] - s[1]) ** 2 for r, s in zip(crudos, pantalla)]
    return math.sqrt(sum(e2) / len(e2))


@dataclass(frozen=True)
class PanelSimulado:
    """Modelo de un panel resistivo montado con defectos: ángulo, escalas y desplazamiento.

    Píxel → crudo:  crudo = escala · R(ángulo) · píxel + origen.  Sirve para las pruebas y los ejercicios.
    """
    escala_x: float = 3700 / 320   # cuentas por píxel en x
    escala_y: float = 3600 / 240
    angulo_grados: float = 1.5     # el panel está algo girado
    origen_x: float = 250.0
    origen_y: float = 300.0
    invertir_y: bool = True        # en el CYD el eje y del panel va al revés que el del LCD
    alto: int = 240

    def crudo(self, xs: float, ys: float) -> tuple[float, float]:
        if self.invertir_y:
            ys = self.alto - ys
        t = math.radians(self.angulo_grados)
        xr = self.escala_x * (math.cos(t) * xs - math.sin(t) * ys) + self.origen_x
        yr = self.escala_y * (math.sin(t) * xs + math.cos(t) * ys) + self.origen_y
        return xr, yr


LINEA = re.compile(r"^CAL\s+(\d)\s+(-?\d+)\s+(-?\d+)\s+(-?[\d.]+)\s+(-?[\d.]+)")


def leer_lineas(lineas) -> tuple[list, list]:
    crudos, pantalla = {}, {}
    for ln in lineas:
        m = LINEA.match(ln.strip())
        if m:
            i = int(m.group(1))
            pantalla[i] = (int(m.group(2)), int(m.group(3)))
            crudos[i] = (float(m.group(4)), float(m.group(5)))
    orden = sorted(crudos)
    return [crudos[i] for i in orden], [pantalla[i] for i in orden]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Calcula la transformación afín de calibración táctil")
    ap.add_argument("archivo", nargs="?", help="texto con las líneas CAL que imprime el ESP32")
    ap.add_argument("--puerto", help="puerto serie del ESP32 (lee hasta tener tres puntos)")
    ap.add_argument("--baudios", type=int, default=115200)
    a = ap.parse_args(argv)
    if a.puerto:
        import serial  # pyserial: solo hace falta con --puerto
        lineas = []
        with serial.Serial(a.puerto, a.baudios, timeout=60) as s:
            while len(leer_lineas(lineas)[0]) < 3:
                lineas.append(s.readline().decode(errors="replace"))
    else:
        with open(a.archivo, encoding="utf-8") if a.archivo else sys.stdin as f:
            lineas = f.readlines()
    crudos, pantalla = leer_lineas(lineas)
    if len(crudos) < 3:
        print("faltan puntos: hacen falta tres líneas CAL", file=sys.stderr)
        return 1
    coef = afin_tres_puntos(crudos[:3], pantalla[:3]) if len(crudos) == 3 else afin_minimos_cuadrados(crudos, pantalla)
    print(f"determinante = {determinante(crudos[:3]):.0f}")
    print(f"a={coef.a:.6f} b={coef.b:.6f} c={coef.c:.2f}  d={coef.d:.6f} e={coef.e:.6f} f={coef.f:.2f}")
    print(f"error en los puntos = {error_rms(coef, crudos, pantalla):.2f} px")
    print("constexpr Afin CALIBRACION = " + coef.linea_c() + ";")
    return 0


if __name__ == "__main__":
    sys.exit(main())
