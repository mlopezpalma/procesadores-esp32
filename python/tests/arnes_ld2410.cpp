// Arnés de PC para test_radar.py: lee bytes por la entrada estándar,
// los pasa por ld2410_trama.h (proyecto 22d) y escribe una línea por
// trama: estado,dmov,emov,drep,erep,ddet[;energías mov;energías rep]
#include <cstdio>
#include "ld2410_trama.h"

int main() {
  ld2410::Lector lec;
  int c;
  while ((c = std::getchar()) != EOF) {
    if (!lec.meter(uint8_t(c))) continue;
    const ld2410::Datos& d = lec.datos;
    std::printf("%u,%u,%u,%u,%u,%u", d.estado, d.distMov, d.energiaMov,
                d.distRep, d.energiaRep, d.distDet);
    if (d.ingenieria) {
      for (int lista = 0; lista < 2; lista++) {
        int n = lista ? d.puertaMaxRep : d.puertaMaxMov;
        const uint8_t* e = lista ? d.energiasRep : d.energiasMov;
        for (int k = 0; k <= n; k++)
          std::printf("%c%u", k ? ',' : ';', e[k]);
      }
    }
    std::printf("\n");
  }
  return 0;
}
