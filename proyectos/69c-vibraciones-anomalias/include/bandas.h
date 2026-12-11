// bandas.h — 32 bandas de energía de una ventana de 256 muestras.
// Es lo mismo que datos.bandas() en python/tinyml: se quita la media,
// ventana de Hann, FFT, potencia |X|²/N y media de 4 casillas por
// banda (la casilla 0, la continua, no se usa), y log10. Con 1 kHz de
// muestreo, cada casilla mide 1000/256 ≈ 3,9 Hz y cada banda ≈ 15,6 Hz.
#pragma once
#include <cmath>
#include "fft.h"

constexpr int N_VENTANA = 256;
constexpr int N_BANDAS = 32;

inline void bandas(const float* x, float* salida) {
  static float re[N_VENTANA], im[N_VENTANA];
  float media = 0;
  for (int i = 0; i < N_VENTANA; i++) media += x[i];
  media /= N_VENTANA;
  for (int i = 0; i < N_VENTANA; i++) {
    float w = 0.5f - 0.5f * cosf(2 * float(M_PI) * i / (N_VENTANA - 1));
    re[i] = (x[i] - media) * w;
    im[i] = 0;
  }
  fft(re, im, N_VENTANA);
  for (int b = 0; b < N_BANDAS; b++) {
    float p = 0;
    for (int k = 4 * b + 1; k <= 4 * b + 4; k++)
      p += (re[k] * re[k] + im[k] * im[k]) / N_VENTANA;
    salida[b] = log10f(p / 4 + 1e-7f);
  }
}
