// Calibración táctil por transformación afín con tres puntos.
// xs = a·xr + b·yr + c ;  ys = d·xr + e·yr + f
// C++ puro (sin Arduino): la prueba de PC lo compila con g++ y lo
// compara con python/tactil/calibracion.py.
#pragma once
#include <cmath>

struct Afin {
  float a, b, c, d, e, f;
};

// Aplica la transformación: de cuentas del ADC a píxeles.
inline void aplicarAfin(const Afin& k, float xr, float yr,
                        float& xs, float& ys) {
  xs = k.a * xr + k.b * yr + k.c;
  ys = k.d * xr + k.e * yr + k.f;
}

// Resuelve los dos sistemas 3 × 3 por la regla de Cramer.
// xr, yr: crudos de los tres toques; xs, ys: píxeles de las cruces.
// Devuelve false si los tres puntos están casi en línea.
inline bool calcularAfin(const float xr[3], const float yr[3],
                         const float xs[3], const float ys[3],
                         Afin& k) {
  const double x1 = xr[0], x2 = xr[1], x3 = xr[2];
  const double y1 = yr[0], y2 = yr[1], y3 = yr[2];
  const double det = x1 * (y2 - y3) - x2 * (y1 - y3)
                   + x3 * (y1 - y2);
  if (std::fabs(det) < 1.0) return false;
  auto resolver = [&](const float s[3], float& p, float& q,
                      float& r) {
    const double s1 = s[0], s2 = s[1], s3 = s[2];
    p = (s1 * (y2 - y3) - s2 * (y1 - y3) + s3 * (y1 - y2)) / det;
    q = (x1 * (s2 - s3) - x2 * (s1 - s3) + x3 * (s1 - s2)) / det;
    r = (x1 * (y2 * s3 - y3 * s2) - x2 * (y1 * s3 - y3 * s1)
         + x3 * (y1 * s2 - y2 * s1)) / det;
  };
  resolver(xs, k.a, k.b, k.c);
  resolver(ys, k.d, k.e, k.f);
  return true;
}
