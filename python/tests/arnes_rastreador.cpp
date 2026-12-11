// Arnés de PC para test_rastreador.py: ejecuta carga.h, geovalla.h y
// planificador.h (proyecto 78a) con órdenes leídas de la entrada:
//   c LAT LON ALT VEL BAT BAN SATS   carga útil: imprime 11 bytes en hex
//   v LAT0 LON0 RADIO HIST           fija la geovalla
//   p LAT LON                        punto: imprime evento y distancia
//   d T TOA MOVIDO ALARMA            decide (estado persistente):
//                                    imprime enviar dormir motivo cubo
#include <cstdio>
#include "carga.h"
#include "geovalla.h"
#include "planificador.h"

int main() {
  rastreo::Geovalla valla;
  rastreo::EstadoEnvio est;
  rastreo::Reglas reglas;
  char c;
  while (std::scanf(" %c", &c) == 1) {
    if (c == 'c') {
      double la, lo, al, ve;
      int bat, ban, sats;
      std::scanf("%lf %lf %lf %lf %d %d %d", &la, &lo, &al, &ve, &bat,
                 &ban, &sats);
      uint8_t b[rastreo::LARGO];
      rastreo::codificar(la, lo, al, ve, bat, uint8_t(ban), sats, b);
      for (uint8_t x : b) std::printf("%02x", x);
      std::printf("\n");
    } else if (c == 'v') {
      std::scanf("%lf %lf %lf %lf", &valla.lat0, &valla.lon0,
                 &valla.radio, &valla.histeresis);
      valla.fuera = false;
    } else if (c == 'p') {
      double la, lo;
      std::scanf("%lf %lf", &la, &lo);
      const int ev = valla.actualizar(la, lo);
      std::printf("%d %.4f\n", ev, valla.distancia(la, lo));
    } else if (c == 'd') {
      long long t, toa;
      double movido;
      int alarma;
      std::scanf("%lld %lld %lf %d", &t, &toa, &movido, &alarma);
      est.t = t;
      const rastreo::Decision d =
          rastreo::decidir(est, reglas, toa, movido, alarma != 0);
      std::printf("%d %d %d %lld\n", d.enviar ? 1 : 0, d.dormir, d.motivo,
                  (long long)est.cubo);
    }
  }
  return 0;
}
