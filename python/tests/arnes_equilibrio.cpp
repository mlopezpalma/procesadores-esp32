// Arnés de PC para test_pendulo.py: ejecuta Equilibrio::paso() de
// equilibrio.h (proyecto 30a) con entradas leídas de la entrada:
//   th dth v vref   (una línea por periodo)  → imprime u
// Uso: arnes_equilibrio lqr(0|1) dt divisor
#include <cstdio>
#include <cstdlib>
#include "equilibrio.h"

int main(int argc, char** argv) {
  if (argc < 4) return 2;
  Ganancias g;
  g.lqr = std::atoi(argv[1]) != 0;
  const float dt = std::atof(argv[2]);
  const int divisor = std::atoi(argv[3]);
  Equilibrio e;
  float th, dth, v, vref;
  while (std::scanf("%f %f %f %f", &th, &dth, &v, &vref) == 4)
    std::printf("%.6f\n", e.paso(g, th, dth, v, vref, dt, divisor));
  return 0;
}
