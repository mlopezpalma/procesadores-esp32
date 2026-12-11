// Arnés de PC para test_brazo.py: ejecuta brazo.h (proyecto 31a).
//   i X Y Z      inversa (codo arriba): imprime «ok q1 q2 q3» o el error
//   d Q1 Q2 Q3   directa: imprime x y z
#include <cstdio>
#include "brazo.h"

int main() {
  brazo::Geometria g;
  char c;
  float v[3];
  while (std::scanf(" %c %f %f %f", &c, &v[0], &v[1], &v[2]) == 4) {
    float r[3];
    if (c == 'i') {
      const auto res = brazo::inversa(g, v, r);
      if (res == brazo::Resultado::Ok)
        std::printf("ok %.7f %.7f %.7f\n", r[0], r[1], r[2]);
      else
        std::printf(res == brazo::Resultado::FueraDeAlcance
                        ? "alcance\n" : "limites\n");
    } else {
      brazo::directa(g, v, r);
      std::printf("%.7f %.7f %.7f\n", r[0], r[1], r[2]);
    }
  }
  return 0;
}
