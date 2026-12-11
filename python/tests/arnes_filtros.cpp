// Arnés de PC para la prueba test_imu.py: lee por la entrada estándar
// líneas «t,ax,ay,az,gx,gy,gz» y escribe, por cada una, el alabeo y el
// cabeceo de los tres filtros de filtros_imu.h (proyecto 21e).
// Uso: arnes dt tau beta alabeo0 cabeceo0
#include <cstdio>
#include <cstdlib>
#include "filtros_imu.h"

int main(int argc, char** argv) {
  if (argc < 6) return 2;
  real_t dt = std::atof(argv[1]), tau = std::atof(argv[2]);
  real_t beta = std::atof(argv[3]);
  imu::Angulos ini{real_t(std::atof(argv[4])),
                   real_t(std::atof(argv[5]))};
  imu::Complementario c(dt, tau);
  imu::Kalman k(dt);
  imu::Madgwick m(dt, beta);
  c.inicia(ini); k.inicia(ini); m.inicia(ini);
  double t, v[6];
  while (std::scanf("%lf,%lf,%lf,%lf,%lf,%lf,%lf", &t, &v[0], &v[1],
                    &v[2], &v[3], &v[4], &v[5]) == 7) {
    real_t a[3] = {real_t(v[0]), real_t(v[1]), real_t(v[2])};
    real_t g[3] = {real_t(v[3]), real_t(v[4]), real_t(v[5])};
    imu::Angulos ec = c.paso(a, g), ek = k.paso(a, g);
    imu::Angulos em = m.paso(a, g);
    std::printf("%.9f,%.9f,%.9f,%.9f,%.9f,%.9f\n", double(ec.alabeo),
                double(ec.cabeceo), double(ek.alabeo),
                double(ek.cabeceo), double(em.alabeo),
                double(em.cabeceo));
  }
  return 0;
}
