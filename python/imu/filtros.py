"""Filtros de fusión de una IMU de 6 ejes (capítulo 21).

Los tres filtros reciben, en cada paso, el acelerómetro en g y el
giróscopo en °/s, y devuelven el alabeo y el cabeceo en grados. Son,
línea a línea, los de include/filtros_imu.h del proyecto 21e: la
prueba tests/test_imu.py compila ese archivo con g++ y comprueba que
dan lo mismo.

- Complementario: integra el giróscopo y corrige con el ángulo del
  acelerómetro con un peso (1 − α), α = τ/(τ + dt).
- Kalman: por cada eje, un estado (ángulo, sesgo del giróscopo).
- Madgwick: cuaternión que se integra con el giróscopo y se corrige
  con un paso de descenso por gradiente de tamaño β.
"""
from __future__ import annotations

import math

import numpy as np

RAD = math.pi / 180.0


def angulos_acel(ax, ay, az):
    """Alabeo y cabeceo (°) a partir de la gravedad medida (g)."""
    alabeo = math.atan2(ay, az)
    cabeceo = math.atan2(-ax, math.sqrt(ay * ay + az * az))
    return alabeo / RAD, cabeceo / RAD


def tasas_euler(gx, gy, gz, alabeo, cabeceo):
    """Derivadas de los ángulos (°/s) a partir del giróscopo (°/s)."""
    f, t = alabeo * RAD, cabeceo * RAD
    dalabeo = gx + (gy * math.sin(f) + gz * math.cos(f)) * math.tan(t)
    dcabeceo = gy * math.cos(f) - gz * math.sin(f)
    return dalabeo, dcabeceo


class Complementario:
    def __init__(self, dt, tau=0.5, inicio=None):
        self.dt = dt
        self.alfa = tau / (tau + dt)
        self.ang = list(inicio) if inicio is not None else None

    def paso(self, a, g):
        ra, ca = angulos_acel(*a)
        if self.ang is None:     # arranque: lo que diga la gravedad
            self.ang = [ra, ca]
            return tuple(self.ang)
        da, dc = tasas_euler(*g, *self.ang)
        al = self.alfa
        self.ang[0] = al * (self.ang[0] + da * self.dt) + (1 - al) * ra
        self.ang[1] = al * (self.ang[1] + dc * self.dt) + (1 - al) * ca
        return tuple(self.ang)


class Kalman1D:
    """Estado (ángulo, sesgo); entrada: tasa (°/s); medida: ángulo."""

    def __init__(self, q_angulo=0.001, q_sesgo=0.003, r_medida=0.03,
                 inicio=0.0):
        self.q_ang, self.q_ses, self.r = q_angulo, q_sesgo, r_medida
        self.ang, self.sesgo = inicio, 0.0
        self.P = [[0.0, 0.0], [0.0, 0.0]]

    def paso(self, medida, tasa, dt):
        P = self.P
        # predicción: el ángulo avanza con la tasa sin sesgo
        self.ang += dt * (tasa - self.sesgo)
        P[0][0] += dt * (dt * P[1][1] - P[0][1] - P[1][0] + self.q_ang)
        P[0][1] -= dt * P[1][1]
        P[1][0] -= dt * P[1][1]
        P[1][1] += self.q_ses * dt
        # corrección con el ángulo del acelerómetro
        s = P[0][0] + self.r
        k0, k1 = P[0][0] / s, P[1][0] / s
        y = medida - self.ang
        self.ang += k0 * y
        self.sesgo += k1 * y
        p00, p01 = P[0][0], P[0][1]
        P[0][0] -= k0 * p00
        P[0][1] -= k0 * p01
        P[1][0] -= k1 * p00
        P[1][1] -= k1 * p01
        return self.ang


class Kalman:
    def __init__(self, dt, inicio=None, **kw):
        self.dt, self.kw, self.inicio = dt, kw, inicio
        self.ejes = None

    def paso(self, a, g):
        ra, ca = angulos_acel(*a)
        if self.ejes is None:
            i = self.inicio if self.inicio is not None else (ra, ca)
            self.ejes = [Kalman1D(inicio=i[0], **self.kw),
                         Kalman1D(inicio=i[1], **self.kw)]
            if self.inicio is None:
                return ra, ca
        da, dc = tasas_euler(*g, self.ejes[0].ang, self.ejes[1].ang)
        return (self.ejes[0].paso(ra, da, self.dt),
                self.ejes[1].paso(ca, dc, self.dt))


class Madgwick:
    """Versión de 6 ejes (sin magnetómetro) del filtro de Madgwick."""

    def __init__(self, dt, beta=0.1, inicio=None):
        self.dt, self.beta = dt, beta
        self.q = [1.0, 0.0, 0.0, 0.0]
        if inicio is not None:
            self.q = cuaternion(*inicio)

    def paso(self, a, g):
        q0, q1, q2, q3 = self.q
        gx, gy, gz = (v * RAD for v in g)
        # derivada del cuaternión por la rotación medida
        d0 = 0.5 * (-q1 * gx - q2 * gy - q3 * gz)
        d1 = 0.5 * (q0 * gx + q2 * gz - q3 * gy)
        d2 = 0.5 * (q0 * gy - q1 * gz + q3 * gx)
        d3 = 0.5 * (q0 * gz + q1 * gy - q2 * gx)
        n = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
        if n > 0.0:
            ax, ay, az = a[0] / n, a[1] / n, a[2] / n
            # error: gravedad prevista por q menos gravedad medida
            f0 = 2 * (q1 * q3 - q0 * q2) - ax
            f1 = 2 * (q0 * q1 + q2 * q3) - ay
            f2 = 2 * (0.5 - q1 * q1 - q2 * q2) - az
            # gradiente = Jᵀ·f (J: jacobiano de la gravedad prevista)
            s0 = -2 * q2 * f0 + 2 * q1 * f1
            s1 = 2 * q3 * f0 + 2 * q0 * f1 - 4 * q1 * f2
            s2 = -2 * q0 * f0 + 2 * q3 * f1 - 4 * q2 * f2
            s3 = 2 * q1 * f0 + 2 * q2 * f1
            ns = math.sqrt(s0 * s0 + s1 * s1 + s2 * s2 + s3 * s3)
            if ns > 0.0:
                d0 -= self.beta * s0 / ns
                d1 -= self.beta * s1 / ns
                d2 -= self.beta * s2 / ns
                d3 -= self.beta * s3 / ns
        q0 += d0 * self.dt
        q1 += d1 * self.dt
        q2 += d2 * self.dt
        q3 += d3 * self.dt
        n = math.sqrt(q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3)
        self.q = [q0 / n, q1 / n, q2 / n, q3 / n]
        return euler(self.q)


def cuaternion(alabeo, cabeceo, guinada=0.0):
    """Cuaternión de unos ángulos de Euler Z-Y-X en grados."""
    f, t, p = alabeo * RAD / 2, cabeceo * RAD / 2, guinada * RAD / 2
    cf, sf, ct, st = math.cos(f), math.sin(f), math.cos(t), math.sin(t)
    cp, sp = math.cos(p), math.sin(p)
    return [cf * ct * cp + sf * st * sp, sf * ct * cp - cf * st * sp,
            cf * st * cp + sf * ct * sp, cf * ct * sp - sf * st * cp]


def euler(q):
    """Alabeo y cabeceo (°) de un cuaternión."""
    q0, q1, q2, q3 = q
    alabeo = math.atan2(2 * (q0 * q1 + q2 * q3),
                        1 - 2 * (q1 * q1 + q2 * q2))
    s = max(-1.0, min(1.0, 2 * (q0 * q2 - q3 * q1)))
    return alabeo / RAD, math.asin(s) / RAD


def ejecutar(filtro, datos):
    """Pasa las muestras por el filtro; devuelve (N, 2) en grados."""
    salida = np.empty((len(datos["t"]), 2))
    for i, (a, g) in enumerate(zip(datos["acel"], datos["giro"])):
        salida[i] = filtro.paso(tuple(a), tuple(g))
    return salida


def solo_acelerometro(datos):
    return np.array([angulos_acel(*a) for a in datos["acel"]])


def solo_giroscopo(datos, inicio):
    """Integra el giróscopo sin corregir: muestra la deriva."""
    dt = 1.0 / datos["fs"]
    ang = list(inicio)
    salida = np.empty((len(datos["t"]), 2))
    for i, g in enumerate(datos["giro"]):
        da, dc = tasas_euler(*g, *ang)
        ang[0] += da * dt
        ang[1] += dc * dt
        salida[i] = ang
    return salida


def error_rms(estimado, datos, desde=0.0):
    """Error cuadrático medio (°) del alabeo y del cabeceo desde t."""
    m = datos["t"] >= desde
    ea = estimado[m, 0] - datos["alabeo"][m]
    ec = estimado[m, 1] - datos["cabeceo"][m]
    return (float(np.sqrt(np.mean(ea ** 2))),
            float(np.sqrt(np.mean(ec ** 2))))
