// Ejercicio 36.13 — Calibración afín por mínimos cuadrados con N
// puntos: ecuaciones normales (MᵀM)·p = Mᵀs, con M = [xr yr 1].
// MᵀM es 3 × 3 y simétrica; se resuelve por Cramer en double.
#pragma once
#include <cmath>
#include "calibracion.h"

inline bool resolver3(const double A[3][3], const double b[3],
                      double x[3]) {
  auto det3 = [](const double m[3][3]) {
    return m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
         - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
         + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
  };
  const double d = det3(A);
  if (std::fabs(d) < 1e-9) return false;
  for (int k = 0; k < 3; k++) {          // columna k cambiada por b
    double B[3][3];
    for (int i = 0; i < 3; i++)
      for (int j = 0; j < 3; j++) B[i][j] = j == k ? b[i] : A[i][j];
    x[k] = det3(B) / d;
  }
  return true;
}

inline bool calcularAfinMC(int n, const float* xr, const float* yr,
                           const float* xs, const float* ys, Afin& k) {
  double A[3][3] = {}, bx[3] = {}, by[3] = {};
  for (int i = 0; i < n; i++) {
    const double f[3] = {xr[i], yr[i], 1.0};
    for (int a = 0; a < 3; a++) {
      for (int b = 0; b < 3; b++) A[a][b] += f[a] * f[b];
      bx[a] += f[a] * xs[i];
      by[a] += f[a] * ys[i];
    }
  }
  double p[3], q[3];
  if (!resolver3(A, bx, p) || !resolver3(A, by, q)) return false;
  k = {(float)p[0], (float)p[1], (float)p[2],
       (float)q[0], (float)q[1], (float)q[2]};
  return true;
}
