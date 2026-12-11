"""Señales de prueba del capítulo de voz, todas con semilla fija.

No son grabaciones: son simulaciones con la física justa para probar
los algoritmos sin micrófono.
- voz_sintetica(): tren de pulsos glotales a f0 (con un vibrato
  lento) filtrado por tres resonadores de formantes, que cambian de
  vocal en cada sílaba, y algunas fricativas (ruido entre 3 y 6 kHz).
  Las sílabas se separan con pausas: la máscara dice dónde hay voz.
- ruido_blanco(), ruido_rosa() (densidad ∝ 1/f) y zumbido() de 50 Hz
  con armónicos impares, como el de un transformador.
- mezclar(): escala el ruido para obtener la SNR pedida.
- snr_db(): SNR de una señal procesada frente a la limpia.
"""
from __future__ import annotations

import numpy as np
from scipy import signal

FS = 16000  # Hz: la frecuencia de ESP-SR y de Whisper

# Formantes F1, F2, F3 (Hz) aproximados de las vocales españolas de
# una voz masculina: valores de orden de magnitud, solo para la prueba
VOCALES = {
    "a": (700, 1300, 2500),
    "e": (450, 1900, 2550),
    "i": (300, 2250, 2900),
    "o": (480, 900, 2450),
    "u": (320, 750, 2350),
}


def _resonador(f, ancho, fs):
    """Par de polos en f con ancho de banda «ancho» (Hz): un formante."""
    r = np.exp(-np.pi * ancho / fs)
    a = [1, -2 * r * np.cos(2 * np.pi * f / fs), r * r]
    return [sum(a)], a                      # ganancia 1 en continua


def vocal(n, fs=FS, f0=120.0, vocal_="a", rng=None):
    """n muestras de una vocal: pulsos glotales a f0 por 3 formantes."""
    rng = rng or np.random.default_rng(80)
    t = np.arange(n) / fs
    # vibrato de 5 Hz y ±2 %: la fase integra la frecuencia
    f = f0 * (1 + 0.02 * np.sin(2 * np.pi * 5 * t + rng.uniform(0, 6)))
    fase = np.cumsum(f) / fs
    pulsos = np.diff(np.floor(fase), prepend=0.0)
    # pulso glotal: decae como un paso bajo de primer orden de 1 kHz
    x = signal.lfilter([1], [1, -np.exp(-2 * np.pi * 1000 / fs)], pulsos)
    for fk, bw in zip(VOCALES[vocal_], (80, 100, 120)):
        b, a = _resonador(fk, bw, fs)
        x = signal.lfilter(b, a, x)
    return x


def fricativa(n, fs=FS, rng=None):
    """Ruido entre 3 y 6 kHz: una «s» o una «f»."""
    rng = rng or np.random.default_rng(81)
    sos = signal.butter(4, [3000, 6000], "bandpass", fs=fs, output="sos")
    return signal.sosfilt(sos, rng.normal(0, 1, n))


def voz_sintetica(duracion=4.0, fs=FS, semilla=80, f0=120.0):
    """(x, mascara): voz sintética de pico ≈ 0,5 y la máscara de voz.

    Sílabas de 0,18 a 0,40 s con pausas de 0,12 a 0,45 s; empieza con
    0,5 s de silencio para que los algoritmos estimen el ruido.
    """
    rng = np.random.default_rng(semilla)
    n = int(duracion * fs)
    x = np.zeros(n)
    voz = np.zeros(n, dtype=bool)
    i = int(0.5 * fs)
    letras = list(VOCALES)
    while True:
        lon = int(rng.uniform(0.18, 0.40) * fs)
        if i + lon > n - int(0.1 * fs):
            break
        s = vocal(lon, fs, f0 * rng.uniform(0.9, 1.15),
                  letras[rng.integers(5)], rng)
        if rng.uniform() < 0.3:            # algunas sílabas con «s»
            k = lon // 4
            s[:k] = 0.15 * fricativa(k, fs, rng) * np.std(s) * 6
        env = np.sin(np.pi * np.arange(lon) / lon) ** 0.5  # ataque suave
        x[i:i + lon] = s * env
        voz[i:i + lon] = True
        i += lon + int(rng.uniform(0.12, 0.45) * fs)
    x *= 0.5 / np.max(np.abs(x))
    return x, voz


def ruido_blanco(n, sigma=1.0, semilla=1):
    return np.random.default_rng(semilla).normal(0, sigma, n)


def ruido_rosa(n, semilla=2):
    """Ruido de densidad espectral ∝ 1/f (−3 dB por octava), σ = 1."""
    b = np.fft.rfft(np.random.default_rng(semilla).normal(0, 1, n))
    f = np.arange(len(b))
    f[0] = 1
    x = np.fft.irfft(b / np.sqrt(f), n)
    return x / np.std(x)


def zumbido(n, fs=FS, f=50.0, armonicos=(1, 3, 5, 7)):
    """Zumbido de red: 50 Hz y armónicos impares que caen como 1/k."""
    t = np.arange(n) / fs
    x = sum(np.sin(2 * np.pi * k * f * t) / k for k in armonicos)
    return x / np.std(x)


def mezclar(limpia, ruido, snr):
    """limpia + ruido escalado para que la SNR sea «snr» dB."""
    ps = np.mean(limpia ** 2)
    pr = np.mean(ruido ** 2)
    g = np.sqrt(ps / (pr * 10 ** (snr / 10)))
    return limpia + g * ruido, g * ruido


def snr_db(limpia, procesada, retardo=0):
    """10·log10(Σs² / Σ(y − s)²) con y adelantada «retardo» muestras."""
    s = np.asarray(limpia, float)
    y = np.asarray(procesada, float)[retardo:]
    m = min(len(s), len(y))
    s, y = s[:m], y[:m]
    return 10 * np.log10(np.sum(s ** 2) / np.sum((y - s) ** 2))


def snr_segmental(limpia, procesada, retardo=0, n=256, mascara=None):
    """Media de la SNR por tramas de n muestras con voz, recortada
    entre −10 y 35 dB, que se parece más a lo que se oye."""
    s = np.asarray(limpia, float)
    y = np.asarray(procesada, float)[retardo:]
    m = min(len(s), len(y)) // n * n
    s, y = s[:m].reshape(-1, n), y[:m].reshape(-1, n)
    v = np.sum(s ** 2, 1) / (np.sum((y - s) ** 2, 1) + 1e-20)
    v = np.clip(10 * np.log10(v + 1e-20), -10, 35)
    if mascara is not None:
        voz = np.asarray(mascara)[:m].reshape(-1, n).mean(1) > 0.5
        v = v[voz]
    return float(np.mean(v))
