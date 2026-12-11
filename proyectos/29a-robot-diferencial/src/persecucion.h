// Navegación por puntos con persecución pura (pure pursuit).
// Busca en el camino el punto que está a una distancia L del robot
// (anticipación) y calcula el arco que lleva hasta él:
//   curvatura k = 2·yr/Ld²,   w = v·k
// yr es la distancia lateral del objetivo vista desde el robot.
// La misma lógica que repo/python/robot/persecucion.py.
#pragma once
#include <math.h>
#include "cinematica.h"

class Persecucion {
 public:
  static constexpr int MAX_PUNTOS = 16;
  float anticipacion = 0.25f;  // L, m
  float vCrucero = 0.20f;      // m/s
  float wMax = 3.0f;           // rad/s
  float tolerancia = 0.03f;    // m para dar por alcanzado el final

  void fijarRuta(const float* xs, const float* ys, int n) {
    n_ = n < MAX_PUNTOS ? n : MAX_PUNTOS;
    for (int i = 0; i < n_; i++) { px_[i] = xs[i]; py_[i] = ys[i]; }
    tramo_ = 0;
  }
  bool activa() const { return n_ >= 2; }
  void cancelar() { n_ = 0; }

  // Devuelve true al llegar. v y w: la orden para este periodo.
  bool paso(const Diferencial& rb, const Pose& p, float& v,
            float& w) {
    v = w = 0;
    if (!activa()) return true;
    float ox, oy;
    objetivo(p.x, p.y, ox, oy);
    const bool ultimo = tramo_ == n_ - 2;
    const float dFin = ultimo ? hypotf(px_[n_ - 1] - p.x,
                                       py_[n_ - 1] - p.y)
                              : INFINITY;
    if (dFin < tolerancia) { cancelar(); return true; }
    // Objetivo en el sistema del robot
    const float dx = ox - p.x, dy = oy - p.y;
    const float xr = cosf(p.th) * dx + sinf(p.th) * dy;
    const float yr = -sinf(p.th) * dx + cosf(p.th) * dy;
    const float d2 = dx * dx + dy * dy;
    const float k = d2 > 1e-12f ? 2 * yr / d2 : 0;
    if (xr < 0) {  // objetivo detrás: gira en el sitio
      w = yr >= 0 ? wMax : -wMax;
      return false;
    }
    v = vCrucero * fminf(1.0f, dFin / anticipacion);
    v = fmaxf(v, 0.25f * vCrucero);  // frena al final
    if (fabsf(v * k) > wMax) v = wMax / fabsf(k);
    w = v * k;
    limitarRuedas(rb, v, w);
    return false;
  }

 private:
  float px_[MAX_PUNTOS], py_[MAX_PUNTOS];
  int n_ = 0, tramo_ = 0;

  // Mayor u en [0, 1] en que el tramo A→B corta el círculo (c, L)
  bool corte(float cx, float cy, int i, float& u) const {
    const float ax = px_[i], ay = py_[i];
    const float dx = px_[i + 1] - ax, dy = py_[i + 1] - ay;
    const float fx = ax - cx, fy = ay - cy;
    const float a = dx * dx + dy * dy;
    if (a < 1e-12f) return false;
    const float b = 2 * (fx * dx + fy * dy);
    const float c = fx * fx + fy * fy - anticipacion * anticipacion;
    const float disc = b * b - 4 * a * c;
    if (disc < 0) return false;
    const float raiz = sqrtf(disc);
    u = (-b + raiz) / (2 * a);
    if (u >= 0 && u <= 1) return true;
    u = (-b - raiz) / (2 * a);
    return u >= 0 && u <= 1;
  }

  void objetivo(float x, float y, float& ox, float& oy) {
    const int fin = n_ - 1;
    if (tramo_ == n_ - 2 &&
        hypotf(px_[fin] - x, py_[fin] - y) <= anticipacion) {
      ox = px_[fin]; oy = py_[fin];
      return;
    }
    int mejor = -1;
    float uMejor = 0, u;
    // Tramo actual y siguiente: gana el corte más avanzado
    for (int i = tramo_; i < tramo_ + 2 && i < n_ - 1; i++) {
      if (corte(x, y, i, u)) { mejor = i; uMejor = u; }
    }
    if (mejor < 0) {  // lejos del camino: punto más cercano
      mejor = tramo_;
      const float ax = px_[mejor], ay = py_[mejor];
      const float dx = px_[mejor + 1] - ax, dy = py_[mejor + 1] - ay;
      uMejor = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy);
      uMejor = fminf(1.0f, fmaxf(0.0f, uMejor));
    }
    tramo_ = mejor;
    ox = px_[mejor] + uMejor * (px_[mejor + 1] - px_[mejor]);
    oy = py_[mejor] + uMejor * (py_[mejor + 1] - py_[mejor]);
  }
};
