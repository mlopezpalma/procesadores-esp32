"""Simulación de un radar FMCW: rampa, mezcla y FFT (capítulo 22).

El emisor manda una rampa (chirp) cuya frecuencia sube linealmente,
f(t) = f0 + S·t, con pendiente S = B/Tc. Su fase es
φtx(t) = 2π·(f0·t + S·t²/2). El eco de un blanco a distancia R
vuelve con un retraso τ = 2R/c: es la misma rampa desplazada.

El mezclador multiplica las dos señales:
cos φtx · cos φrx = ½·cos(φtx − φrx) + ½·cos(φtx + φrx).
El segundo término está a unos 48 GHz y lo elimina el filtro paso
bajo; queda la señal de frecuencia intermedia (IF),
φtx(t) − φtx(t − τ) = 2π·(f0·τ + S·τ·t − S·τ²/2),
un tono de frecuencia fb = S·τ = 2·S·R/c: la frecuencia de batido es
proporcional a la distancia. Su fase, 2π·f0·τ = 4π·R/λ, cambia de
una rampa a la siguiente si el blanco se mueve: de ahí la velocidad.

Los parámetros por defecto (banda de 24,00 a 24,25 GHz) son los de
la hoja de datos del HLK-LD2410; la duración de la rampa, la
frecuencia de muestreo y el número de rampas son supuestos, porque
Hi-Link no los publica.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

C = 299_792_458.0  # m/s


@dataclass
class Parametros:
    f0: float = 24.0e9      # Hz, inicio de la rampa
    B: float = 250e6        # Hz, ancho de banda barrido
    Tc: float = 100e-6      # s, duración de la rampa (supuesta)
    fs: float = 2e6         # Hz, muestreo de la IF (supuesto)
    Tr: float = 100e-6      # s, de una rampa a la siguiente

    @property
    def S(self):            # pendiente (Hz/s)
        return self.B / self.Tc

    @property
    def lam(self):          # longitud de onda (m)
        return C / self.f0

    @property
    def resolucion(self):   # m
        return C / (2 * self.B)

    @property
    def n(self):            # muestras por rampa
        return int(round(self.Tc * self.fs))


def fase_tx(t, p):
    return 2 * np.pi * (p.f0 * t + p.S * t * t / 2)


def mezclar(fase_a, fase_b):
    """Salida del mezclador tras el paso bajo: ½·cos(φa − φb)·2."""
    return np.cos(fase_a - fase_b)


def senal_if(blancos, p, rampa=0, ruido=0.0, semilla=0):
    """Muestras de la IF de una rampa. blancos: [(R, v, amplitud)].

    La distancia del blanco en cada instante es R + v·(rampa·Tr + t);
    la amplitud del eco cae como 1/R² (la potencia, como 1/R⁴: la
    ecuación del radar), referida a 1 m.
    """
    t = np.arange(p.n) / p.fs
    x = np.zeros(p.n)
    for R, v, a in blancos:
        Rt = R + v * (rampa * p.Tr + t)
        tau = 2 * Rt / C
        x += a / R ** 2 * mezclar(fase_tx(t, p), fase_tx(t - tau, p))
    if ruido:
        x += np.random.default_rng(semilla).normal(0, ruido, p.n)
    return x


def perfil(x, p, relleno=8):
    """FFT de la IF con ventana de Hann. Devuelve (distancia, amplitud).

    relleno: factor de ceros añadidos; afina el dibujo del pico, pero
    no mejora la resolución, que sigue siendo c/2B."""
    n = len(x) * relleno
    w = np.hanning(len(x))
    X = np.fft.rfft((x - np.mean(x)) * w, n)
    fb = np.fft.rfftfreq(n, 1 / p.fs)
    return fb * C / (2 * p.S), 2 * np.abs(X) / np.sum(w)


def picos(dist, amp, umbral=0.05):
    """Máximos locales por encima de umbral·máximo (distancias en m)."""
    m = amp.max() * umbral
    i = np.where((amp[1:-1] > amp[:-2]) & (amp[1:-1] >= amp[2:])
                 & (amp[1:-1] > m))[0] + 1
    return [float(dist[k]) for k in i]


def velocidad(blancos, p, rampas=64):
    """Velocidad (m/s) del blanco más fuerte por la fase entre rampas.

    En cada rampa se toma la FFT en la casilla del pico; su fase
    avanza Δφ = 4π·v·Tr/λ de una rampa a la siguiente."""
    fases = []
    k = None
    for r in range(rampas):
        x = senal_if(blancos, p, rampa=r)
        X = np.fft.rfft(x * np.hanning(len(x)))
        if k is None:
            k = int(np.argmax(np.abs(X[1:]))) + 1
        fases.append(np.angle(X[k]))
    dphi = np.angle(np.exp(1j * np.diff(np.unwrap(fases)))).mean()
    # un blanco que se aleja (v > 0) alarga τ y hace crecer la fase
    return float(dphi * p.lam / (4 * np.pi * p.Tr))
