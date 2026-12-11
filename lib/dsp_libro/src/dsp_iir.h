// dsp_iir.h — filtros IIR del libro (capítulo 64): biquads en forma
// directa II traspuesta (float) y en forma directa I (Q15 con
// coeficientes Q14), y cascadas de secciones de segundo orden (SOS).
// Coeficientes de cada sección: b0, b1, b2, a1, a2 (a0 = 1), como en
// scipy.signal y ESP-DSP.
#pragma once
#include <math.h>
#include <stdint.h>
#include "dsp_fir.h"   // satura16

namespace dsp {

// Forma directa II traspuesta: dos estados por sección.
//   y  = b0·x + s1
//   s1 = b1·x − a1·y + s2
//   s2 = b2·x − a2·y
// En coma flotante es la forma con menos operaciones y la más robusta.
struct BiquadF32 {
  float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0;
  float s1 = 0, s2 = 0;
  void coeficientes(const float c[5]) {
    b0 = c[0]; b1 = c[1]; b2 = c[2]; a1 = c[3]; a2 = c[4];
  }
  float paso(float x) {
    const float y = b0 * x + s1;
    s1 = b1 * x - a1 * y + s2;
    s2 = b2 * x - a2 * y;
    return y;
  }
  void reinicia() { s1 = s2 = 0; }
};

// Cascada de hasta MAX secciones de segundo orden
template <int MAX>
class SosF32 {
 public:
  void inicia(const float (*c)[5], int secciones) {
    n_ = secciones > MAX ? MAX : secciones;
    for (int k = 0; k < n_; k++) {
      s_[k].coeficientes(c[k]);
      s_[k].reinicia();
    }
  }
  BiquadF32& seccion(int k) { return s_[k]; }
  int secciones() const { return n_; }
  float paso(float x) {
    for (int k = 0; k < n_; k++) x = s_[k].paso(x);
    return x;
  }
  void bloque(const float* x, float* y, int len) {
    for (int i = 0; i < len; i++) y[i] = paso(x[i]);
  }

 private:
  BiquadF32 s_[MAX];
  int n_ = 0;
};

// Biquad en coma fija: muestras Q15 y coeficientes Q14 (Q2.14, de −2 a
// 2). Forma directa I: guarda dos entradas y dos salidas, y suma los
// cinco productos (Q29) en 64 bits, sin desbordamiento interno; solo
// redondea la salida. Cada sección añade así un error ≤ 1/2 LSB.
struct BiquadQ14 {
  int32_t b0 = 1 << 14, b1 = 0, b2 = 0, a1 = 0, a2 = 0;
  int32_t x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  void coeficientes(const int16_t c[5]) {
    b0 = c[0]; b1 = c[1]; b2 = c[2]; a1 = c[3]; a2 = c[4];
  }
  int16_t paso(int16_t x0) {
    int64_t acc = (int64_t)b0 * x0 + (int64_t)b1 * x1 +
                  (int64_t)b2 * x2 - (int64_t)a1 * y1 -
                  (int64_t)a2 * y2;
    const int16_t y = satura16((acc + (1 << 13)) >> 14);
    x2 = x1; x1 = x0; y2 = y1; y1 = y;
    return y;
  }
  void reinicia() { x1 = x2 = y1 = y2 = 0; }
};

template <int MAX>
class SosQ14 {
 public:
  void inicia(const int16_t (*c)[5], int secciones) {
    n_ = secciones > MAX ? MAX : secciones;
    for (int k = 0; k < n_; k++) {
      s_[k].coeficientes(c[k]);
      s_[k].reinicia();
    }
  }
  int16_t paso(int16_t x) {
    for (int k = 0; k < n_; k++) x = s_[k].paso(x);
    return x;
  }
  void bloque(const int16_t* x, int16_t* y, int len) {
    for (int i = 0; i < len; i++) y[i] = paso(x[i]);
  }

 private:
  BiquadQ14 s_[MAX];
  int n_ = 0;
};

// Biquads del Audio EQ Cookbook (W3C 2021; R. Bristow-Johnson), para
// recalcular en la placa un ecualizador o un notch sin el PC.
// tipo: 0 paso bajo, 1 paso alto, 2 paso banda (0 dB), 3 notch,
// 4 peaking, 5 shelf bajo, 6 shelf alto. Devuelve b0 b1 b2 a1 a2.
inline void cookbook(int tipo, float f0, float fs, float q,
                     float ganancia_db, float c[5]) {
  const float A = powf(10.0f, ganancia_db / 40.0f);
  const float w0 = 2.0f * (float)M_PI * f0 / fs;
  const float cw = cosf(w0), al = sinf(w0) / (2.0f * q);
  const float ra = 2.0f * sqrtf(A) * al;
  float b[3], a[3];
  switch (tipo) {
    case 0: b[0] = (1 - cw) / 2; b[1] = 1 - cw; b[2] = b[0];
            a[0] = 1 + al; a[1] = -2 * cw; a[2] = 1 - al; break;
    case 1: b[0] = (1 + cw) / 2; b[1] = -(1 + cw); b[2] = b[0];
            a[0] = 1 + al; a[1] = -2 * cw; a[2] = 1 - al; break;
    case 2: b[0] = al; b[1] = 0; b[2] = -al;
            a[0] = 1 + al; a[1] = -2 * cw; a[2] = 1 - al; break;
    case 3: b[0] = 1; b[1] = -2 * cw; b[2] = 1;
            a[0] = 1 + al; a[1] = -2 * cw; a[2] = 1 - al; break;
    case 4: b[0] = 1 + al * A; b[1] = -2 * cw; b[2] = 1 - al * A;
            a[0] = 1 + al / A; a[1] = -2 * cw; a[2] = 1 - al / A;
            break;
    case 5: b[0] = A * ((A + 1) - (A - 1) * cw + ra);
            b[1] = 2 * A * ((A - 1) - (A + 1) * cw);
            b[2] = A * ((A + 1) - (A - 1) * cw - ra);
            a[0] = (A + 1) + (A - 1) * cw + ra;
            a[1] = -2 * ((A - 1) + (A + 1) * cw);
            a[2] = (A + 1) + (A - 1) * cw - ra; break;
    default: b[0] = A * ((A + 1) + (A - 1) * cw + ra);
            b[1] = -2 * A * ((A - 1) + (A + 1) * cw);
            b[2] = A * ((A + 1) + (A - 1) * cw - ra);
            a[0] = (A + 1) - (A - 1) * cw + ra;
            a[1] = 2 * ((A - 1) - (A + 1) * cw);
            a[2] = (A + 1) - (A - 1) * cw - ra; break;
  }
  c[0] = b[0] / a[0]; c[1] = b[1] / a[0]; c[2] = b[2] / a[0];
  c[3] = a[1] / a[0]; c[4] = a[2] / a[0];
}

}  // namespace dsp
