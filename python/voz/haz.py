"""Formación de haz de retardo y suma con dos micrófonos: la
referencia de dsp::RetardoSuma de dsp_voz.h.

Geometría: micrófono 1 en x = −d/2 y micrófono 2 en x = +d/2; el
ángulo θ se mide desde la perpendicular a la línea que los une
(θ > 0 hacia el micrófono 2). Una onda plana que llega desde θ toca
antes el micrófono 2, con una diferencia de tiempos τ = d·sen θ / c.

Para apuntar a θ₀ se retrasa el micrófono 2 τ₀ = d·sen θ₀ / c y se
promedia: y = ½·[x₁(t) + x₂(t − τ₀)]. Una onda de frecuencia f que
llega desde θ sale multiplicada por
    |B(f, θ)| = |cos(π·f·d·(sen θ − sen θ₀)/c)|.
Para que sea causal se retrasan los dos canales D = (K − 1)/2
muestras más; el retardo fraccionario del canal 2 lo hace un FIR de
K coeficientes: un sinc desplazado y enventanado con Hamming.
"""
from __future__ import annotations

import numpy as np
from scipy import signal

C_SONIDO = 343.0  # m/s en aire a 20 °C


def retardo_s(d, theta_grados, c=C_SONIDO):
    return d * np.sin(np.radians(theta_grados)) / c


def fir_retardo(retardo_muestras, K=31):
    """FIR de K coeficientes que retrasa «retardo_muestras» (real)."""
    n = np.arange(K)
    h = np.sinc(n - retardo_muestras) * np.hamming(K)
    return h / np.sum(h)


def retardo_y_suma(x1, x2, d, theta0, fs, K=31, c=C_SONIDO):
    """Salida apuntando a theta0; retrasada (K − 1)/2 muestras."""
    D = (K - 1) // 2
    tau = retardo_s(d, theta0, c) * fs
    h2 = fir_retardo(D + tau, K)
    y1 = np.concatenate([np.zeros(D), np.asarray(x1, float)])[:len(x1)]
    y2 = signal.lfilter(h2, [1.0], x2)
    return 0.5 * (y1 + y2)


def patron(f, theta, d, theta0, c=C_SONIDO):
    """|B(f, θ)| teórico del par de micrófonos (θ en grados)."""
    u = np.sin(np.radians(theta)) - np.sin(np.radians(theta0))
    return np.abs(np.cos(np.pi * f * d * u / c))


def f_aliasing(d, c=C_SONIDO):
    """Por encima de c/(2d) aparecen lóbulos de rejilla al apuntar a
    los lados (|sen θ − sen θ₀| puede llegar a 2)."""
    return c / (2 * d)


def onda_plana(s, fs, d, theta, c=C_SONIDO, K=63):
    """(x1, x2): lo que capta cada micrófono de una fuente s lejana."""
    tau = retardo_s(d, theta, c) * fs
    D = (K - 1) // 2
    x1 = signal.lfilter(fir_retardo(D + tau / 2, K), [1.0], s)
    x2 = signal.lfilter(fir_retardo(D - tau / 2, K), [1.0], s)
    return x1, x2
