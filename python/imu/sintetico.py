"""Lecturas sintéticas de una IMU con la verdad conocida (capítulo 21).

El movimiento son tres ángulos de Euler (convención aeronáutica Z-Y-X:
guiñada ψ, cabeceo θ y alabeo φ) que varían como senos. De ellos salen,
sin aproximaciones, lo que mediría una IMU ideal:

- acelerómetro (en g): la gravedad vista desde el cuerpo,
  (−sen θ, cos θ·sen φ, cos θ·cos φ), más una aceleración lineal
  opcional (sacudidas), un sesgo y ruido blanco;
- giróscopo (en °/s): la velocidad angular en ejes del cuerpo,
  p = φ' − ψ'·sen θ,
  q = θ'·cos φ + ψ'·cos θ·sen φ,
  r = −θ'·sen φ + ψ'·cos θ·cos φ,
  más un sesgo constante y ruido blanco.

El ruido por defecto corresponde a la densidad espectral del MPU6050
(400 µg/√Hz y 0,005 °/s/√Hz, hoja de datos PS-MPU-6000A, tabla 6.2
y 6.1) con un ancho de banda igual a fs/2. El sesgo del giróscopo es
un residuo supuesto tras una calibración rápida, no un dato del chip.
"""
from __future__ import annotations

import numpy as np

G_DPS = 180.0 / np.pi  # rad/s → °/s


def movimiento(t):
    """Ángulos verdaderos (rad) y sus derivadas (rad/s) en cada t."""
    w1, w2, w3 = 2 * np.pi * 0.20, 2 * np.pi * 0.13, 2 * np.pi * 0.05
    a1, a2, a3 = np.radians([30.0, 20.0, 45.0])
    phi0 = np.radians(25.0)              # alabeo de partida: 25°
    phi = phi0 + a1 * np.sin(w1 * t)
    th = a2 * np.sin(w2 * t + 0.5)
    psi = a3 * np.sin(w3 * t)
    dphi = a1 * w1 * np.cos(w1 * t)
    dth = a2 * w2 * np.cos(w2 * t + 0.5)
    dpsi = a3 * w3 * np.cos(w3 * t)
    return phi, th, psi, dphi, dth, dpsi


def generar(duracion=20.0, fs=200.0, ruido_acel_densidad=400e-6,
            ruido_giro_densidad=0.005, sesgo_giro=(1.5, -0.8, 0.5),
            sacudidas=True, semilla=1):
    """Devuelve un diccionario con t, acel (g), giro (°/s) y la verdad.

    ruido_*_densidad: densidad espectral (g/√Hz y °/s/√Hz). La
    desviación típica de cada muestra es densidad·√(fs/2).
    sacudidas: entre 8 y 10 s se suma una aceleración lineal de 0,3 g
    a 3 Hz en el eje x, que engaña al acelerómetro y no al giróscopo.
    """
    rng = np.random.default_rng(semilla)
    t = np.arange(0.0, duracion, 1.0 / fs)
    phi, th, psi, dphi, dth, dpsi = movimiento(t)
    p = dphi - dpsi * np.sin(th)
    q = dth * np.cos(phi) + dpsi * np.cos(th) * np.sin(phi)
    r = -dth * np.sin(phi) + dpsi * np.cos(th) * np.cos(phi)
    giro = np.column_stack([p, q, r]) * G_DPS
    acel = np.column_stack([-np.sin(th),
                            np.cos(th) * np.sin(phi),
                            np.cos(th) * np.cos(phi)])
    if sacudidas:
        en = (t >= 8.0) & (t < 10.0)
        acel[en, 0] += 0.3 * np.sin(2 * np.pi * 3.0 * t[en])
    banda = np.sqrt(fs / 2.0)
    acel += rng.normal(0.0, ruido_acel_densidad * banda, acel.shape)
    giro += rng.normal(0.0, ruido_giro_densidad * banda, giro.shape)
    giro += np.asarray(sesgo_giro)
    return {"t": t, "fs": fs, "acel": acel, "giro": giro,
            "alabeo": np.degrees(phi), "cabeceo": np.degrees(th),
            "guinada": np.degrees(psi)}


def guardar_csv(datos, ruta):
    """Escribe t, ax, ay, az, gx, gy, gz: lo que lee el arnés C++."""
    m = np.column_stack([datos["t"], datos["acel"], datos["giro"]])
    np.savetxt(ruta, m, delimiter=",", fmt="%.9f")
