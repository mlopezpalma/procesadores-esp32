// Capítulo 62 — Arnés para probar calculo.h del componente propio en
// el PC: lee pares «T HR» de la entrada y escribe el DPV en kPa.
#include <cstdio>
#include "calculo.h"

int main() {
  float t, hr;
  while (std::scanf("%f %f", &t, &hr) == 2)
    std::printf("%.6f\n", deficit_vapor_calculo::deficit_kpa(t, hr));
  return 0;
}
