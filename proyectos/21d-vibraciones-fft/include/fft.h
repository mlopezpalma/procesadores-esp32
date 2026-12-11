// FFT compleja de base 2, iterativa y en el sitio (Cooley-Tukey).
// n debe ser potencia de 2. re e im entran con la señal y salen con
// el espectro. Coste: n·log2(n)/2 mariposas.
#pragma once
#include <cmath>

inline void fft(float* re, float* im, int n) {
  // 1) reordenación por inversión de bits
  for (int i = 1, j = 0; i < n; i++) {
    int bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      float t = re[i]; re[i] = re[j]; re[j] = t;
      t = im[i]; im[i] = im[j]; im[j] = t;
    }
  }
  // 2) etapas de mariposas de longitud 2, 4, ..., n
  for (int len = 2; len <= n; len <<= 1) {
    float ang = -2.0f * float(M_PI) / len;
    float wr = cosf(ang), wi = sinf(ang);
    for (int i = 0; i < n; i += len) {
      float cr = 1, ci = 0;               // giro w^k
      for (int k = 0; k < len / 2; k++) {
        int a = i + k, b = a + len / 2;
        float tr = re[b] * cr - im[b] * ci;
        float ti = re[b] * ci + im[b] * cr;
        re[b] = re[a] - tr; im[b] = im[a] - ti;
        re[a] += tr; im[a] += ti;
        float nr = cr * wr - ci * wi;
        ci = cr * wi + ci * wr;
        cr = nr;
      }
    }
  }
}
