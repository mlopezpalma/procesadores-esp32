// Arnés de PC para test_radar.py: decodifica con ld2450_trama.h
// (proyecto 22e) y escribe x,y,v,resolución de cada blanco.
#include <cstdio>
#include "ld2450_trama.h"

int main() {
  ld2450::Lector lec;
  int c;
  while ((c = std::getchar()) != EOF) {
    if (!lec.meter(uint8_t(c))) continue;
    for (const ld2450::Blanco& b : lec.blancos)
      if (b.valido)
        std::printf("%d,%d,%d,%u\n", b.x, b.y, b.v, b.resolucion);
  }
  return 0;
}
