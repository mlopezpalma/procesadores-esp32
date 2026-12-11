// dsp_fir.h — filtros FIR del libro (capítulo 64): en coma flotante y
// en coma fija Q15, con búfer circular. Sin dependencias de Arduino:
// se compila igual en el ESP32 que con g++ en el PC (pruebas pytest).
#pragma once
#include <stdint.h>
#include <string.h>

namespace dsp {

// y[n] = suma de h[k]·x[n-k], k = 0..N-1. La línea de retardo se guarda
// dos veces seguidas (2N valores): así las N muestras más recientes
// están siempre contiguas desde z[pos] y el bucle no comprueba el
// final del búfer en cada producto.
class FirF32 {
 public:
  // memoria: 2·n floats que pone quien llama (estática o en PSRAM)
  void inicia(const float* h, int n, float* memoria) {
    h_ = h;
    n_ = n;
    z_ = memoria;
    pos_ = 0;
    memset(z_, 0, sizeof(float) * 2 * n);
  }
  float paso(float x) {
    pos_ = (pos_ == 0 ? n_ : pos_) - 1;   // la más reciente, delante
    z_[pos_] = z_[pos_ + n_] = x;
    const float* z = z_ + pos_;           // z[k] = x[n-k]
    float acc = 0.0f;
    for (int k = 0; k < n_; k++) acc += h_[k] * z[k];
    return acc;
  }
  void bloque(const float* x, float* y, int len) {
    for (int i = 0; i < len; i++) y[i] = paso(x[i]);
  }

 private:
  const float* h_ = nullptr;
  float* z_ = nullptr;
  int n_ = 0, pos_ = 0;
};

// Satura un entero ancho al rango de int16_t
inline int16_t satura16(int64_t v) {
  return v > 32767 ? 32767 : (v < -32768 ? -32768 : (int16_t)v);
}

// FIR en Q15: coeficientes y muestras son enteros de 16 bits que valen
// entero/32768. Cada producto es Q30 y se suma en 64 bits, así que la
// suma es exacta; solo se redondea una vez, al volver a Q15, con un
// error de ±1/2 LSB como mucho (más la saturación si se pasa de 1).
class FirQ15 {
 public:
  void inicia(const int16_t* h, int n, int16_t* memoria) {
    h_ = h;
    n_ = n;
    z_ = memoria;
    pos_ = 0;
    memset(z_, 0, sizeof(int16_t) * 2 * n);
  }
  int16_t paso(int16_t x) {
    pos_ = (pos_ == 0 ? n_ : pos_) - 1;
    z_[pos_] = z_[pos_ + n_] = x;
    const int16_t* z = z_ + pos_;
    int64_t acc = 0;
    for (int k = 0; k < n_; k++) acc += (int32_t)h_[k] * z[k];
    return satura16((acc + (1 << 14)) >> 15);   // redondeo, Q30->Q15
  }
  void bloque(const int16_t* x, int16_t* y, int len) {
    for (int i = 0; i < len; i++) y[i] = paso(x[i]);
  }

 private:
  const int16_t* h_ = nullptr;
  int16_t* z_ = nullptr;
  int n_ = 0, pos_ = 0;
};

}  // namespace dsp
