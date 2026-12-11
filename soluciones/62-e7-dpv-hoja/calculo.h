// Capítulo 62, ejercicio 7 — DPV de hoja: es(T hoja) − e del aire,
// con T hoja = T aire − diferencia. Misma fórmula de Magnus.
#pragma once
#include <cmath>

namespace deficit_vapor_calculo {

inline float presion_saturacion_kpa(float t_c) {
  return 0.61094f * std::exp(17.625f * t_c / (t_c + 243.04f));
}

// diferencia_hoja > 0: la hoja está más fría que el aire
inline float deficit_kpa(float t_c, float hr,
                         float diferencia_hoja = 0.0f) {
  if (std::isnan(t_c) || std::isnan(hr)) return NAN;
  if (hr < 0.0f || hr > 100.0f) return NAN;
  if (t_c < -40.0f || t_c > 60.0f) return NAN;
  const float e_aire = presion_saturacion_kpa(t_c) * hr / 100.0f;
  return presion_saturacion_kpa(t_c - diferencia_hoja) - e_aire;
}

}  // namespace deficit_vapor_calculo
