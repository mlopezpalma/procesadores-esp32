// Geodesia para el capítulo 23: distancia por la fórmula del
// haversine, rumbo inicial y geovalla circular con histéresis.
// La Tierra se toma como una esfera de radio medio 6 371 km; el
// error frente al elipsoide WGS-84 es del orden del 0,5 %.
#pragma once
#include <math.h>

constexpr double RADIO_TIERRA_M = 6371000.0;

inline double aRad(double g) { return g * M_PI / 180.0; }

// Distancia en metros sobre la esfera entre (lat1, lon1) y
// (lat2, lon2), en grados decimales.
inline double distanciaHaversine(double lat1, double lon1,
                                 double lat2, double lon2) {
  double dLat = aRad(lat2 - lat1), dLon = aRad(lon2 - lon1);
  double s1 = sin(dLat / 2), s2 = sin(dLon / 2);
  double h = s1 * s1 + cos(aRad(lat1)) * cos(aRad(lat2)) * s2 * s2;
  return 2 * RADIO_TIERRA_M * asin(sqrt(h));
}

// Rumbo inicial de 1 a 2, en grados desde el norte (0-360).
inline double rumboInicial(double lat1, double lon1, double lat2,
                           double lon2) {
  double p1 = aRad(lat1), p2 = aRad(lat2), dl = aRad(lon2 - lon1);
  double y = sin(dl) * cos(p2);
  double x = cos(p1) * sin(p2) - sin(p1) * cos(p2) * cos(dl);
  double r = atan2(y, x) * 180.0 / M_PI;
  return r < 0 ? r + 360.0 : r;
}

// Geovalla circular: «dentro» cambia a falso solo al pasar de
// radio + histeresis, y a cierto solo al bajar de radio. Así el
// ruido de la posición (unos metros) no hace parpadear la alarma.
struct Geovalla {
  double lat, lon, radio, histeresis;
  bool dentro = true;
  bool actualizar(double la, double lo) {   // devuelve si cambió
    double d = distanciaHaversine(lat, lon, la, lo);
    bool antes = dentro;
    if (dentro && d > radio + histeresis) dentro = false;
    else if (!dentro && d < radio) dentro = true;
    return dentro != antes;
  }
};
