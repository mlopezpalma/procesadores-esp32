// Capítulo 62 — El cálculo del déficit de presión de vapor, sin
// nada de ESPHome, para poder probarlo con g++ en el PC.
// Presión de vapor de saturación sobre agua líquida con la fórmula
// de Magnus y los coeficientes de Alduchov y Eskridge (1996):
//   es(T) = 0,61094 kPa · exp(17,625·T / (T + 243,04 °C))
// DPV = es(T) · (1 − HR/100): lo que le falta al aire para saturarse.
#pragma once
#include <cmath>

namespace deficit_vapor_calculo {

inline float presion_saturacion_kpa(float t_c) {
  return 0.61094f * std::exp(17.625f * t_c / (t_c + 243.04f));
}

// Devuelve NAN si los datos no tienen sentido físico.
inline float deficit_kpa(float t_c, float hr) {
  if (std::isnan(t_c) || std::isnan(hr)) return NAN;
  if (hr < 0.0f || hr > 100.0f) return NAN;   // fuera de rango
  if (t_c < -40.0f || t_c > 60.0f) return NAN; // fuera del ajuste
  return presion_saturacion_kpa(t_c) * (1.0f - hr / 100.0f);
}

}  // namespace deficit_vapor_calculo
