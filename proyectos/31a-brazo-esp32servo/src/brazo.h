// Cinemática de un brazo de 3 grados de libertad: base (q1), hombro
// (q2) y codo (q3). Las mismas fórmulas que repo/python/robot/brazo.py:
//   directa: ρ = a2·cos q2 + a3·cos(q2+q3)
//            x = ρ·cos q1,  y = ρ·sin q1
//            z = d1 + a2·sin q2 + a3·sin(q2+q3)
//   inversa: q1 = atan2(y, x)
//            c3 = (ρ² + s² − a2² − a3²)/(2·a2·a3),  s = z − d1
//            q3 = −acos(c3) (codo arriba),  q2 = atan2(s, ρ) − atan2(…)
// Ángulos en radianes y longitudes en metros. Sin Arduino: también
// se compila en el PC para las pruebas.
#pragma once
#include <math.h>

namespace brazo {

struct Geometria {
  float d1 = 0.070f, a2 = 0.100f, a3 = 0.120f;  // m (hipótesis)
  float qMin[3] = {-1.5707963f, 0.0f, -2.6179939f};  // −90°, 0°, −150°
  float qMax[3] = {1.5707963f, 3.1415927f, 0.0f};    // 90°, 180°, 0°
};

inline void directa(const Geometria& g, const float q[3], float p[3]) {
  const float rho = g.a2 * cosf(q[1]) + g.a3 * cosf(q[1] + q[2]);
  p[0] = rho * cosf(q[0]);
  p[1] = rho * sinf(q[0]);
  p[2] = g.d1 + g.a2 * sinf(q[1]) + g.a3 * sinf(q[1] + q[2]);
}

enum class Resultado { Ok, FueraDeAlcance, FueraDeLimites };

inline Resultado inversa(const Geometria& g, const float p[3],
                         float q[3], bool codoArriba = true) {
  const float rho = hypotf(p[0], p[1]);
  const float s = p[2] - g.d1;
  float c3 = (rho * rho + s * s - g.a2 * g.a2 - g.a3 * g.a3) /
             (2 * g.a2 * g.a3);
  if (c3 > 1.0f + 1e-6f || c3 < -1.0f - 1e-6f)
    return Resultado::FueraDeAlcance;
  c3 = fminf(1.0f, fmaxf(-1.0f, c3));
  q[2] = codoArriba ? -acosf(c3) : acosf(c3);
  q[1] = atan2f(s, rho) - atan2f(g.a3 * sinf(q[2]),
                                 g.a2 + g.a3 * cosf(q[2]));
  q[0] = rho > 1e-6f ? atan2f(p[1], p[0]) : 0.0f;
  for (int i = 0; i < 3; i++) {
    if (q[i] < g.qMin[i] - 1e-4f || q[i] > g.qMax[i] + 1e-4f)
      return Resultado::FueraDeLimites;
  }
  return Resultado::Ok;
}

// 10s³ − 15s⁴ + 6s⁵: de 0 a 1 sin saltos de velocidad ni aceleración
inline float quintica(float s) {
  s = fminf(1.0f, fmaxf(0.0f, s));
  return s * s * s * (10 - 15 * s + 6 * s * s);
}

// Servo de modelismo: ancho de pulso de usMin (0°) a usMax (180°).
// Ángulo del servo = signo·q + cero (cómo está montado).
struct Servo {
  float usMin = 500, usMax = 2400, cero = 0, signo = 1;
  float pulso(float q) const {
    float a = signo * q + cero;
    a = fminf(3.1415927f, fmaxf(0.0f, a));
    return usMin + (usMax - usMin) * a / 3.1415927f;
  }
};

}  // namespace brazo
