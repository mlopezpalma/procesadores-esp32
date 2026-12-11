// dsp_voz.h — voz del libro (capítulo «Voz: reducción de ruido y
// reconocimiento»): reducción de ruido por tramas (puerta espectral,
// sustracción espectral y Wiener), filtro adaptativo LMS/NLMS con
// detector de doble habla de Geigel, retardo y suma con dos
// micrófonos, detector de voz con suelo de ruido y MFCC.
// Sin Arduino: las pruebas lo compilan con g++ en el PC y lo comparan
// con python/voz. Usa dsp::fft de dsp_analisis.h.
#pragma once
#include <math.h>
#include <stdint.h>
#include <string.h>
#include "dsp_analisis.h"

namespace dsp {

// ---------------------------------------------------------------
// Reducción de ruido: tramas de 512 muestras cada 256, ventana √Hann
// en el análisis y en la síntesis, solape y suma. Retardo: 256
// muestras (16 ms a 16 kHz). Modo 0 puerta, 1 sustracción, 2 Wiener.
class ReductorRuido {
 public:
  static constexpr int N = 512, H = 256, K = N / 2 + 1;
  int modo = 2;
  float alfa = 2.0f, beta = 0.02f;     // sobresustracción y suelo
  float kappa = 4.0f, g_min = 0.1f;    // puerta y ganancia mínima
  float a_dd = 0.98f, lam = 0.95f;     // memorias de ξ y del ruido
  float umbral_db = 4.0f;              // trama de ruido si E < Er+4
  int tramas_iniciales = 10;           // 0,16 s de ruido al empezar
  bool ultima_ruido = true;            // lo decidió la última trama

  void inicia() {
    for (int i = 0; i < N; i++) {
      w_[i] = sqrtf(0.5f - 0.5f * cosf(2.0f * (float)M_PI * i / N));
      entrada_[i] = ola_[i] = 0;
    }
    for (int k = 0; k < K; k++) ruido_[k] = ant_[k] = 0;
    m_ = 0;
  }

  // H muestras de entrada → H de salida, retrasadas N − H
  void bloque(const float* x, float* y) {
    memmove(entrada_, entrada_ + H, sizeof(float) * (N - H));
    memcpy(entrada_ + N - H, x, sizeof(float) * H);
    for (int i = 0; i < N; i++) {
      re_[i] = entrada_[i] * w_[i];
      im_[i] = 0;
    }
    fft(re_, im_, N);
    double e = 0;
    for (int k = 0; k < K; k++) {
      p_[k] = re_[k] * re_[k] + im_[k] * im_[k];
      e += p_[k];
    }
    e /= K;
    actualiza_ruido((float)e);
    for (int k = 0; k < K; k++) {
      const float g = ganancia(k);
      re_[k] *= g; im_[k] *= g;
      if (k > 0 && k < N / 2) {        // la otra mitad, conjugada
        re_[N - k] = re_[k];
        im_[N - k] = -im_[k];
      }
    }
    // IFFT = conj(FFT(conj(Y)))/N; solo se usa la parte real
    for (int i = 0; i < N; i++) im_[i] = -im_[i];
    fft(re_, im_, N);
    for (int i = 0; i < N; i++) ola_[i] += re_[i] / N * w_[i];
    memcpy(y, ola_, sizeof(float) * H);
    memmove(ola_, ola_ + H, sizeof(float) * (N - H));
    memset(ola_ + N - H, 0, sizeof(float) * H);
    m_++;
  }
  const float* ruido() const { return ruido_; }

 private:
  void actualiza_ruido(float e) {
    if (m_ == 0) return;               // media trama de ceros
    if (m_ <= tramas_iniciales) {
      for (int k = 0; k < K; k++) ruido_[k] += (p_[k] - ruido_[k]) / m_;
      ultima_ruido = true;
      return;
    }
    double er = 0;
    for (int k = 0; k < K; k++) er += ruido_[k];
    er /= K;
    const float libre =
        10.0f * log10f((e + 1e-20f) / ((float)er + 1e-20f));
    ultima_ruido = libre < umbral_db;
    if (ultima_ruido)
      for (int k = 0; k < K; k++)
        ruido_[k] = lam * ruido_[k] + (1 - lam) * p_[k];
  }

  float ganancia(int k) {
    float g;
    if (m_ <= tramas_iniciales) {
      g = g_min;
    } else {
      const float gamma = p_[k] / (ruido_[k] + 1e-20f);
      if (modo == 0) {
        g = gamma > kappa ? 1.0f : g_min;
      } else if (modo == 1) {
        float g2 = 1 - alfa / (gamma + 1e-20f);
        const float suelo = beta / (gamma + 1e-20f);
        if (g2 < suelo) g2 = suelo;
        g = sqrtf(g2 < 1 ? g2 : 1);
      } else {
        const float m1 = gamma - 1 > 0 ? gamma - 1 : 0;
        const float xi = a_dd * ant_[k] / (ruido_[k] + 1e-20f) +
                         (1 - a_dd) * m1;
        g = xi / (1 + xi);
        if (g < g_min) g = g_min;
      }
    }
    ant_[k] = g * g * p_[k];
    return g;
  }

  float w_[N], entrada_[N], ola_[N], re_[N], im_[N];
  float p_[K], ruido_[K], ant_[K];
  int m_ = 0;
};

// ---------------------------------------------------------------
// LMS/NLMS de L coeficientes. Memoria del llamador: w[L] y x[2L]
// (búfer circular duplicado: x_n es contiguo en x[i … i+L−1]).
// paso(ref, d) devuelve e = d − wᵀ·x_n, la salida limpia.
class FiltroNLMS {
 public:
  float mu = 0.5f, eps = 1e-6f;
  bool normalizado = true;
  float geigel = 0;                // 0: sin detector de doble habla
  int retencion = 0;               // muestras congelado tras detectar
  bool doble_habla = false;

  void inicia(float* w, float* x, int L) {
    w_ = w; x_ = x; L_ = L; i_ = 0; pot_ = 0; congelado_ = 0;
    for (int k = 0; k < L; k++) w_[k] = 0;
    for (int k = 0; k < 2 * L; k++) x_[k] = 0;
  }

  float paso(float ref, float d) {
    i_ = (i_ == 0 ? L_ : i_) - 1;
    const float viejo = x_[i_];        // x[n − L], que sale
    x_[i_] = x_[i_ + L_] = ref;
    pot_ += ref * ref - viejo * viejo;
    if (pot_ < 0) pot_ = 0;
    const float* xn = x_ + i_;
    float y = 0;
    for (int k = 0; k < L_; k++) y += w_[k] * xn[k];
    const float e = d - y;
    if (geigel > 0) {
      float maximo = 0;
      for (int k = 0; k < L_; k++) {
        const float a = fabsf(xn[k]);
        if (a > maximo) maximo = a;
      }
      if (fabsf(d) > geigel * maximo) congelado_ = retencion;
    }
    doble_habla = congelado_ > 0;
    if (congelado_ > 0) {
      congelado_--;
    } else {
      const float paso = normalizado ? mu * e / (eps + pot_) : mu * e;
      for (int k = 0; k < L_; k++) w_[k] += paso * xn[k];
    }
    return e;
  }
  const float* coeficientes() const { return w_; }

 private:
  float *w_ = nullptr, *x_ = nullptr;
  int L_ = 0, i_ = 0, congelado_ = 0;
  float pot_ = 0;
};

// ---------------------------------------------------------------
// Retardo y suma con dos micrófonos separados d metros, apuntando a
// theta grados: y = ½·[x1(t − D) + x2(t − D − τ0)], τ0 = d·sen θ0/c.
// El retardo fraccionario lo hace un FIR sinc·Hamming de K = 31.
class RetardoSuma {
 public:
  static constexpr int K = 31, D = (K - 1) / 2;
  void inicia(float d, float theta_grados, float fs, float c = 343.0f) {
    tau_ = d * sinf(theta_grados * (float)M_PI / 180.0f) / c * fs;
    float s = 0;
    for (int n = 0; n < K; n++) {
      const float t = n - (D + tau_);
      const float pt = (float)M_PI * t;
      const float sinc = fabsf(t) < 1e-6f ? 1.0f : sinf(pt) / pt;
      const float a = 2.0f * (float)M_PI * n / (K - 1);
      h_[n] = sinc * (0.54f - 0.46f * cosf(a));  // Hamming
      s += h_[n];
    }
    for (int n = 0; n < K; n++) h_[n] /= s;
    for (int n = 0; n < 2 * K; n++) b1_[n] = b2_[n] = 0;
    i_ = 0;
  }
  float paso(float x1, float x2) {
    i_ = (i_ == 0 ? K : i_) - 1;
    b1_[i_] = b1_[i_ + K] = x1;
    b2_[i_] = b2_[i_ + K] = x2;
    float y2 = 0;
    for (int n = 0; n < K; n++) y2 += h_[n] * b2_[i_ + n];
    return 0.5f * (b1_[i_ + D] + y2);
  }
  float retardo_muestras() const { return tau_; }

 private:
  float h_[K], b1_[2 * K], b2_[2 * K], tau_ = 0;
  int i_ = 0;
};

// ---------------------------------------------------------------
// Detector de voz con suelo de ruido adaptativo: el suelo baja de
// golpe y sube «subida» dB por bloque; voz si E > suelo + umbral.
struct VadSuelo {
  float umbral = 6.0f, subida = 0.02f;
  int retencion = 6;
  float suelo = 0, energia = -120;
  bool empezado = false;
  int quedan = 0;
  bool bloque(const float* x, int n) {
    double s = 0;
    for (int i = 0; i < n; i++) s += (double)x[i] * x[i];
    energia = 10.0f * (float)log10(s / n + 1e-12);
    if (!empezado || energia < suelo) {
      suelo = energia;
      empezado = true;
    } else {
      suelo += subida;
    }
    const bool voz = energia > suelo + umbral;
    if (voz) {
      quedan = retencion;
    } else if (quedan > 0) {
      quedan--;
      return true;
    }
    return voz;
  }
};

// ---------------------------------------------------------------
// MFCC: trama de NVENT muestras ya preenfatizadas → NCEP coeficientes.
// Cada cajón k cae en la subida de un filtro (canal_[k]) con peso p y
// en la bajada del anterior con peso 1 − p: dos productos por cajón.
struct Preenfasis {
  float a = 0.97f, ant = 0;
  float paso(float x) {
    const float y = x - a * ant;
    ant = x;
    return y;
  }
};

template <int NVENT = 400, int NFFT = 512, int NMEL = 26, int NCEP = 13>
class Mfcc {
 public:
  static constexpr int K = NFFT / 2 + 1;
  void inicia(float fs) {
    for (int n = 0; n < NVENT; n++)
      ham_[n] =
          0.54f - 0.46f * cosf(2.0f * (float)M_PI * n / (NVENT - 1));
    float b[NMEL + 2];
    const float mmax = 2595.0f * log10f(1.0f + fs / 2 / 700.0f);
    for (int m = 0; m < NMEL + 2; m++)
      b[m] = 700.0f *
             (powf(10.0f, mmax * m / (NMEL + 1) / 2595.0f) - 1);
    for (int k = 0; k < K; k++) {
      const float f = k * fs / NFFT;
      canal_[k] = -1;
      peso_[k] = 0;
      for (int m = 0; m <= NMEL; m++) {
        if (f >= b[m] && f < b[m + 1]) {
          canal_[k] = (int16_t)m;
          peso_[k] = (f - b[m]) / (b[m + 1] - b[m]);
          break;
        }
      }
    }
    for (int i = 0; i < NCEP; i++)
      for (int m = 0; m < NMEL; m++)
        dct_[i][m] = sqrtf((i == 0 ? 1.0f : 2.0f) / NMEL) *
                     cosf((float)M_PI * i * (m + 0.5f) / NMEL);
  }

  void calcula(const float* trama, float* c) {
    for (int n = 0; n < NFFT; n++) {
      re_[n] = n < NVENT ? trama[n] * ham_[n] : 0;
      im_[n] = 0;
    }
    fft(re_, im_, NFFT);
    float e[NMEL];
    for (int m = 0; m < NMEL; m++) e[m] = 0;
    for (int k = 0; k < K; k++) {
      const int m = canal_[k];
      if (m < 0) continue;
      const float p = re_[k] * re_[k] + im_[k] * im_[k];
      if (m < NMEL) e[m] += peso_[k] * p;
      if (m > 0) e[m - 1] += (1 - peso_[k]) * p;
    }
    for (int m = 0; m < NMEL; m++)
      e[m] = logf(e[m] > 1e-10f ? e[m] : 1e-10f);
    for (int i = 0; i < NCEP; i++) {
      float s = 0;
      for (int m = 0; m < NMEL; m++) s += dct_[i][m] * e[m];
      c[i] = s;
    }
  }

 private:
  float ham_[NVENT], re_[NFFT], im_[NFFT], peso_[K], dct_[NCEP][NMEL];
  int16_t canal_[K];
};

}  // namespace dsp
