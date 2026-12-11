// analisis.h — una ventana de vibración → error de reconstrucción y
// valor eficaz, con el mismo cálculo del proyecto 69c: 32 bandas,
// normalización de la máquina sana y autocodificador int8. Aquí con
// red_int8 en lugar de TFLM: da los mismos bytes (capítulo 68) y no
// hay que preparar el intérprete en cada despertar.
#pragma once
#include <cmath>
#include "bandas.h"
#include "modelo_vibraciones.h"
#include "normalizacion.h"

struct Ventana {
  float error;   // error cuadrático medio de la reconstrucción
  float rms;     // valor eficaz sin la media, en g
};

inline Ventana analizar(const float* x) {
  static int8_t ent[N_BANDAS], sal[N_BANDAS];
  static int8_t trabajo[2 * vibraciones_tam_max];
  float b[N_BANDAS], media = 0, rms = 0;
  for (int i = 0; i < N_VENTANA; i++) media += x[i];
  media /= N_VENTANA;
  for (int i = 0; i < N_VENTANA; i++)
    rms += (x[i] - media) * (x[i] - media);
  bandas(x, b);
  for (int i = 0; i < N_BANDAS; i++)
    ent[i] = red_int8::cuantizar(
        red_vibraciones, (b[i] - banda_media[i]) / banda_desv[i]);
  red_int8::inferir(red_vibraciones, ent, sal, trabajo);
  float error = 0;
  const red_int8::Red& r = red_vibraciones;
  for (int i = 0; i < N_BANDAS; i++) {
    const float e = (int32_t(ent[i]) - r.cero_ent) * r.esc_ent;
    const float d = red_int8::descuantizar(r, sal[i]) - e;
    error += d * d / N_BANDAS;
  }
  return {error, sqrtf(rms / N_VENTANA)};
}
