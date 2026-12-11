// Geovalla circular con histéresis para el nodo (capítulo 78). Usa la
// aproximación equirectangular: alrededor del centro, x = R·Δλ·cos φ0
// e y = R·Δφ. Sale al pasar de radio + histéresis; entra al bajar de
// radio. La misma lógica que python/rastreador/geovalla.py (Circulo).
#pragma once
#include <math.h>

namespace rastreo {

constexpr double R_TIERRA = 6371000.0;
constexpr double GRADO = M_PI / 180.0;

enum Evento { NADA = 0, SALIDA = 1, ENTRADA = 2 };

struct Geovalla {
  double lat0 = 0, lon0 = 0;   // centro, grados
  double radio = 300;          // m
  double histeresis = 20;      // m
  bool fuera = false;          // se guarda en la memoria RTC

  double distancia(double lat, double lon) const {
    const double x =
        R_TIERRA * (lon - lon0) * GRADO * cos(lat0 * GRADO);
    const double y = R_TIERRA * (lat - lat0) * GRADO;
    return sqrt(x * x + y * y);
  }

  Evento actualizar(double lat, double lon) {
    const double d = distancia(lat, lon);
    if (!fuera && d > radio + histeresis) {
      fuera = true;
      return SALIDA;
    }
    if (fuera && d < radio) {
      fuera = false;
      return ENTRADA;
    }
    return NADA;
  }
};

}  // namespace rastreo
