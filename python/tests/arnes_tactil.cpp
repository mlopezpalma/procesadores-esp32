// Arnés de PC para calibracion.h y gestos.h (proyecto 36a).
// Entrada por stdin:
//   C xr1 yr1 xr2 yr2 xr3 yr3 xs1 ys1 xs2 ys2 xs3 ys3  -> coeficientes
//   G t tocando x y                                   -> evento
#include <cstdio>
#include <cstring>
#include "calibracion.h"
#include "gestos.h"

int main() {
  char tipo[4];
  Gestos g;
  while (std::scanf("%3s", tipo) == 1) {
    if (std::strcmp(tipo, "C") == 0) {
      float xr[3], yr[3], xs[3], ys[3];
      for (int i = 0; i < 3; i++) std::scanf("%f %f", &xr[i], &yr[i]);
      for (int i = 0; i < 3; i++) std::scanf("%f %f", &xs[i], &ys[i]);
      Afin k;
      if (!calcularAfin(xr, yr, xs, ys, k)) { std::puts("ALINEADOS"); continue; }
      std::printf("%.9g %.9g %.9g %.9g %.9g %.9g\n", k.a, k.b, k.c, k.d, k.e, k.f);
    } else {
      unsigned t; int toca, x, y;
      std::scanf("%u %d %d %d", &t, &toca, &x, &y);
      std::printf("%d\n", (int)g.actualizar(t, toca != 0, x, y));
    }
  }
}
