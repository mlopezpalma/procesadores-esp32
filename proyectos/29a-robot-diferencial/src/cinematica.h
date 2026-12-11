// Cinemática del robot diferencial y odometría con dos encoders.
// Las mismas fórmulas que repo/python/robot/diferencial.py:
//   directa:  v = r·(wd + wi)/2      w = r·(wd − wi)/b
//   inversa:  wi = (v − w·b/2)/r     wd = (v + w·b/2)/r
// La pose avanza por arcos: exacto si v y w no cambian en el periodo.
// No usa nada de Arduino: se compila también en el PC (pruebas).
#pragma once
#include <math.h>
#include <stdint.h>

struct Pose {
  float x = 0, y = 0, th = 0;  // m, m, rad (antihorario)
};

struct Diferencial {
  float radio = 0.0325f;       // m (rueda de 65 mm, hipótesis)
  float via = 0.150f;          // m entre ruedas (hipótesis)
  int32_t cuentasVuelta = 1320;  // 11 × 4 × 30 (encoder de 26b)
  float wRuedaMax = 19.9f;     // rad/s a 12 V (motor de 26b)
};

// (v, w) del cuerpo → velocidades de las ruedas en rad/s
inline void ruedasDesdeCuerpo(const Diferencial& r, float v, float w,
                              float& wi, float& wd) {
  wi = (v - w * r.via / 2) / r.radio;
  wd = (v + w * r.via / 2) / r.radio;
}

// Escala v y w a la vez si una rueda pasa de su tope: el camino
// (la curvatura w/v) no cambia, solo la rapidez con que se recorre.
inline void limitarRuedas(const Diferencial& r, float& v, float& w) {
  float wi, wd;
  ruedasDesdeCuerpo(r, v, w, wi, wd);
  const float mayor = fmaxf(fabsf(wi), fabsf(wd));
  if (mayor > r.wRuedaMax) {
    const float f = r.wRuedaMax / mayor;
    v *= f;
    w *= f;
  }
}

inline float normalizarAngulo(float a) {
  return atan2f(sinf(a), cosf(a));
}

// Avanza la pose ds metros girando dth radianes (arco exacto)
inline void avanzarPose(Pose& p, float ds, float dth) {
  const float mitad = dth / 2;
  const float f = fabsf(mitad) < 1e-4f
                      ? 1 - mitad * mitad / 6  // serie de sin(x)/x
                      : sinf(mitad) / mitad;
  const float a = p.th + mitad;
  p.x += ds * f * cosf(a);
  p.y += ds * f * sinf(a);
  p.th += dth;
}

struct Odometria {
  Diferencial rb;
  Pose pose;
  float recorrido = 0;  // m recorridos (en valor absoluto)

  // dci, dcd: cuentas de cada encoder desde la llamada anterior
  void actualizar(int32_t dci, int32_t dcd) {
    const float k = 2 * float(M_PI) * rb.radio / rb.cuentasVuelta;
    const float dsi = k * dci, dsd = k * dcd;
    const float ds = (dsi + dsd) / 2;
    avanzarPose(pose, ds, (dsd - dsi) / rb.via);
    recorrido += fabsf(ds);
  }
};
