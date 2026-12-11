// Disparo (trigger) de osciloscopio por flanco de subida con
// histéresis, y medidas de la traza. C++ puro: se prueba en el PC.
#pragma once
#include <cstddef>
#include <cstdint>

// Primer índice i en [0, n) en el que la señal, tras haber estado
// por debajo de nivel − hist, cruza hacia arriba nivel.
// Devuelve −1 si no hay disparo.
inline long buscarDisparo(const uint16_t* x, size_t n, int nivel,
                          int hist) {
  bool armado = false;
  for (size_t i = 0; i < n; i++) {
    if (x[i] < nivel - hist) armado = true;
    else if (armado && x[i] >= nivel) return (long)i;
  }
  return -1;
}

// Frecuencia por cuenta de disparos en un bloque de n muestras.
inline float frecuenciaHz(const uint16_t* x, size_t n, int nivel,
                          int hist, float fs) {
  long primero = -1, ultimo = -1, cuenta = 0;
  size_t i = 0;
  while (i < n) {
    const long k = buscarDisparo(x + i, n - i, nivel, hist);
    if (k < 0) break;
    const long pos = (long)i + k;
    if (primero < 0) primero = pos;
    else cuenta++;
    ultimo = pos;
    i = pos + 1;
  }
  if (cuenta == 0) return 0;
  return cuenta * fs / (ultimo - primero);
}
