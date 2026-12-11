"""Detector de actividad de voz con suelo de ruido adaptativo: la
referencia de dsp::VadSuelo de dsp_voz.h.

Por bloques de n muestras:
- energía E = 10·log10(media x² + 10⁻¹²) en dB (dBFS − 3 para un seno);
- el suelo de ruido S baja de golpe si E < S (el ruido nunca es menor
  que el mínimo) y sube despacio, «subida» dB por bloque, si E ≥ S:
  sigue al ruido aunque cambie, pero no a la voz, que dura poco;
- hay voz si E > S + umbral; la decisión se mantiene «retencion»
  bloques para no cortar las consonantes finales.
"""
from __future__ import annotations

import numpy as np


class VadSuelo:
    def __init__(self, umbral=6.0, subida=0.02, retencion=6):
        self.umbral, self.subida, self.retencion = umbral, subida, retencion
        self.suelo = None
        self.quedan = 0
        self.energia = -120.0

    def bloque(self, x) -> bool:
        x = np.asarray(x, float)
        e = 10 * np.log10(np.mean(x * x) + 1e-12)
        self.energia = e
        if self.suelo is None or e < self.suelo:
            self.suelo = e
        else:
            self.suelo += self.subida
        voz = e > self.suelo + self.umbral
        if voz:
            self.quedan = self.retencion
        elif self.quedan > 0:
            self.quedan -= 1
            return True
        return voz


def decidir(x, n=256, **kw):
    v = VadSuelo(**kw)
    return np.array([v.bloque(x[i:i + n])
                     for i in range(0, len(x) - n + 1, n)])


def acierto(decisiones, mascara, n=256):
    """Fracción de bloques bien clasificados (voz si > 50 % es voz)."""
    m = len(decisiones) * n
    real = np.asarray(mascara)[:m].reshape(-1, n).mean(1) > 0.5
    return float(np.mean(real == decisiones))
