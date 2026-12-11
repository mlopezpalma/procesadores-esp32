// FFT de base 2 «in situ» (Cooley-Tukey), sin bibliotecas.
// re[] e im[] tienen n elementos y n es potencia de 2.
#pragma once
#include <math.h>
#include <stddef.h>

inline void fft(float* re, float* im, size_t n) {
  // 1) reordenar por inversión de bits del índice
  for (size_t i = 1, j = 0; i < n; i++) {
    size_t bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      float t = re[i]; re[i] = re[j]; re[j] = t;
      t = im[i]; im[i] = im[j]; im[j] = t;
    }
  }
  // 2) mariposas: bloques de 2, 4, 8... n puntos
  for (size_t largo = 2; largo <= n; largo <<= 1) {
    float ang = -2.0f * (float)M_PI / largo;
    float wr = cosf(ang), wi = sinf(ang);
    for (size_t i = 0; i < n; i += largo) {
      float cr = 1.0f, ci = 0.0f;  // factor de giro actual
      for (size_t k = 0; k < largo / 2; k++) {
        size_t a = i + k, b = a + largo / 2;
        float tr = re[b] * cr - im[b] * ci;
        float ti = re[b] * ci + im[b] * cr;
        re[b] = re[a] - tr; im[b] = im[a] - ti;
        re[a] += tr;        im[a] += ti;
        float t = cr * wr - ci * wi;
        ci = cr * wi + ci * wr;
        cr = t;
      }
    }
  }
}
