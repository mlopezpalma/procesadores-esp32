// Arnés de PC para test_robot_movil.py: ejecuta cinematica.h y
// persecucion.h (proyecto 29a) con órdenes leídas de la entrada:
//   o DCI DCD          odometría: imprime x y th
//   r N x1 y1 … xN yN  fija la ruta
//   p X Y TH           un paso de pure pursuit: imprime v w fin
#include <cstdio>
#include "cinematica.h"
#include "persecucion.h"

int main() {
  Odometria odo;
  Persecucion pp;
  Diferencial rb;
  char c;
  while (std::scanf(" %c", &c) == 1) {
    if (c == 'o') {
      long a, b;
      if (std::scanf("%ld %ld", &a, &b) != 2) return 1;
      odo.actualizar(a, b);
      std::printf("%.7f %.7f %.7f\n", odo.pose.x, odo.pose.y,
                  odo.pose.th);
    } else if (c == 'r') {
      int n;
      float xs[16], ys[16];
      if (std::scanf("%d", &n) != 1) return 1;
      for (int i = 0; i < n; i++) std::scanf("%f %f", &xs[i], &ys[i]);
      pp.fijarRuta(xs, ys, n);
    } else if (c == 'p') {
      Pose p;
      if (std::scanf("%f %f %f", &p.x, &p.y, &p.th) != 3) return 1;
      float v, w;
      const bool fin = pp.paso(rb, p, v, w);
      std::printf("%.7f %.7f %d\n", v, w, fin ? 1 : 0);
    }
  }
  return 0;
}
