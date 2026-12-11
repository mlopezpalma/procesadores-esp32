// Arnés de PC para test_robot_autonomo.py: ejecuta comportamiento.h
// (proyecto 75a) con una línea de entradas por paso:
//   t orden vMando wMando tMando vista e tLinea dObst tObst dPersona
//   tPersona inclinacion vBateria
// (dObst o dPersona negativos = infinito). Imprime: estado v w motivo.
#include <cstdio>
#include "comportamiento.h"

int main() {
  robot::Comportamiento c;
  robot::Entradas e;
  int orden, vista;
  while (std::scanf("%d %d %f %f %d %d %f %d %f %d %f %d %f %f", &e.t,
                    &orden, &e.vMando, &e.wMando, &e.tMando, &vista,
                    &e.eLinea, &e.tLinea, &e.dObst, &e.tObst,
                    &e.dPersona, &e.tPersona, &e.inclinacion,
                    &e.vBateria) == 14) {
    e.orden = robot::Orden(orden);
    e.lineaVista = vista != 0;
    if (e.dObst < 0) e.dObst = INFINITY;
    if (e.dPersona < 0) e.dPersona = INFINITY;
    const robot::Salida s = c.paso(e);
    std::printf("%d %.6f %.6f %d\n", s.estado, s.v, s.w, s.motivo);
  }
  return 0;
}
