// dsp_analisis.h — análisis de señal del libro (capítulos 64 y 65):
// FFT de base 2, ventanas, nivel en dBFS, Goertzel, DTMF, frecuencia
// fundamental por autocorrelación y detector de voz (energía y cruces
// por cero). Sin Arduino: también se compila con g++ en el PC.
#pragma once
#include <math.h>
#include <stdint.h>

namespace dsp {

// FFT compleja de base 2 sobre re[] e im[] (n potencia de 2), en el
// sitio: reordenación por inversión de bits y log2(n) etapas de
// mariposas. Coste: (n/2)·log2(n) mariposas de 4 productos.
inline void fft(float* re, float* im, int n) {
  for (int i = 1, j = 0; i < n; i++) {       // inversión de bits
    int bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      float t = re[i]; re[i] = re[j]; re[j] = t;
      t = im[i]; im[i] = im[j]; im[j] = t;
    }
  }
  for (int lon = 2; lon <= n; lon <<= 1) {   // etapas
    const float ang = -2.0f * (float)M_PI / lon;
    const float wr = cosf(ang), wi = sinf(ang);
    for (int i = 0; i < n; i += lon) {
      float cr = 1.0f, ci = 0.0f;            // giro w^k
      for (int k = 0; k < lon / 2; k++) {
        const int a = i + k, b = a + lon / 2;
        const float tr = re[b] * cr - im[b] * ci;
        const float ti = re[b] * ci + im[b] * cr;
        re[b] = re[a] - tr; im[b] = im[a] - ti;
        re[a] += tr; im[a] += ti;
        const float t = cr * wr - ci * wi;
        ci = cr * wi + ci * wr;
        cr = t;
      }
    }
  }
}

// Ventanas de n puntos (simétricas): 0 rect., 1 Hann, 2 Hamming,
// 3 Blackman
inline float ventana(int tipo, int k, int n) {
  const float x = 2.0f * (float)M_PI * k / (n - 1);
  switch (tipo) {
    case 1: return 0.5f - 0.5f * cosf(x);
    case 2: return 0.54f - 0.46f * cosf(x);
    case 3: return 0.42f - 0.5f * cosf(x) + 0.08f * cosf(2 * x);
    default: return 1.0f;
  }
}

// Nivel de un bloque en dBFS (un seno de amplitud 1 da 0 dBFS)
inline float dbfs(const float* x, int n) {
  double s = 0;
  for (int i = 0; i < n; i++) s += (double)x[i] * x[i];
  const double rms = sqrt(s / n);
  return 20.0f * (float)log10(rms * 1.41421356 + 1e-12);
}

// Goertzel: |X(f)|² de un solo cajón con una recursión de segundo
// orden, s[n] = x[n] + 2cos(w)·s[n−1] − s[n−2], w = 2π·f/fs.
// Coste: un producto y dos sumas por muestra, más tres al final.
inline float goertzel(const float* x, int n, float f, float fs) {
  const float c = 2.0f * cosf(2.0f * (float)M_PI * f / fs);
  float s1 = 0, s2 = 0;
  for (int i = 0; i < n; i++) {
    const float s0 = x[i] + c * s1 - s2;
    s2 = s1;
    s1 = s0;
  }
  return s1 * s1 + s2 * s2 - c * s1 * s2;
}

// DTMF (UIT-T Q.23): una frecuencia de fila y otra de columna.
// Devuelve la tecla o 0 si no hay tono válido en el bloque.
inline char dtmf(const float* x, int n, float fs) {
  static const float filas[4] = {697, 770, 852, 941};
  static const float cols[4] = {1209, 1336, 1477, 1633};
  static const char teclas[17] = "123A456B789C*0#D";
  float pf[4], pc[4], energia = 0;
  for (int i = 0; i < n; i++) energia += x[i] * x[i];
  int fi = 0, co = 0;
  for (int k = 0; k < 4; k++) {
    pf[k] = goertzel(x, n, filas[k], fs);
    pc[k] = goertzel(x, n, cols[k], fs);
    if (pf[k] > pf[fi]) fi = k;
    if (pc[k] > pc[co]) co = k;
  }
  // Un seno de amplitud a da |X|² = (a·n/2)² y energía a²·n/2:
  // cada tono debe dar al menos el 10 % de lo que daría si toda la
  // energía del bloque fuera suya (margen para tonos desviados)
  const float minimo = 0.1f * energia * n / 2.0f;
  if (pf[fi] < minimo || pc[co] < minimo) return 0;
  for (int k = 0; k < 4; k++) {     // la segunda de cada grupo, lejos
    if (k != fi && pf[k] > 0.1f * pf[fi]) return 0;
    if (k != co && pc[k] > 0.1f * pc[co]) return 0;
  }
  return teclas[fi * 4 + co];
}

// Frecuencia fundamental por autocorrelación normalizada:
// r(t) = Σ x[i]·x[i+t] / sqrt(Σx[i]² · Σx[i+t]²), t entre fs/fmax y
// fs/fmin. Toma el primer máximo local que llega al 90 % del mayor
// (evita saltar a la octava baja) y lo afina con una parábola por los
// tres puntos. Devuelve 0 si la correlación es menor que 0,5.
inline float tono_autocorrelacion(const float* x, int n, float fs,
                                  float fmin, float fmax) {
  const int tmin = (int)(fs / fmax), tmax = (int)(fs / fmin) + 1;
  if (tmax + 2 >= n) return 0;
  auto r = [&](int t) {
    double s = 0, e1 = 0, e2 = 0;
    for (int i = 0; i + t < n; i++) {
      s += (double)x[i] * x[i + t];
      e1 += (double)x[i] * x[i];
      e2 += (double)x[i + t] * x[i + t];
    }
    return (float)(s / (sqrt(e1 * e2) + 1e-20));
  };
  float mejor = -1;
  for (int t = tmin; t <= tmax; t++) {
    const float v = r(t);
    if (v > mejor) mejor = v;
  }
  if (mejor < 0.5f) return 0;
  for (int t = tmin + 1; t < tmax; t++) {
    const float a = r(t - 1), b = r(t), c = r(t + 1);
    if (b >= a && b >= c && b >= 0.9f * mejor) {
      const float den = a - 2 * b + c;
      const float d = den != 0 ? 0.5f * (a - c) / den : 0;
      return fs / (t + d);
    }
  }
  return 0;
}

// Detector de actividad de voz por bloques: energía en dBFS y tasa de
// cruces por cero (cruces por muestra). Voz si la energía supera el
// umbral y la tasa no es la de un ruido de banda ancha.
struct DetectorVoz {
  float umbral_dbfs = -45.0f;   // por encima del ruido de fondo
  float zcr_max = 0.25f;        // el ruido blanco da ≈ 0,5
  int retencion = 8;            // bloques que se mantiene tras la voz
  int quedan = 0;
  float ultima_energia = -120, ultima_zcr = 0;
  bool bloque(const float* x, int n) {
    int cruces = 0;
    for (int i = 1; i < n; i++)
      if ((x[i - 1] < 0) != (x[i] < 0)) cruces++;
    ultima_zcr = (float)cruces / (n - 1);
    ultima_energia = dbfs(x, n);
    const bool voz = ultima_energia > umbral_dbfs &&
                     ultima_zcr < zcr_max;
    if (voz) quedan = retencion;
    else if (quedan > 0) quedan--;
    return voz || quedan > 0;
  }
};

}  // namespace dsp
