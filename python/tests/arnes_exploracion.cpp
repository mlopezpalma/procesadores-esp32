// Arnés de PC para test_exploracion.py: lee por la entrada estándar
// líneas «filtro v1 v2 …» y escribe la salida del filtro de
// exploracion_libro.h (repo/lib) para esa secuencia, una cifra por
// lectura. Filtros: ig, may, int, mm, ex, ton, his.
#include <cstdio>
#include <cstring>
#include <sstream>
#include <iostream>
#include <string>
#include "exploracion_libro.h"

int main() {
  std::string linea;
  while (std::getline(std::cin, linea)) {
    std::istringstream es(linea);
    std::string f;
    es >> f;
    plc::FiltroIguales<5> ig;
    plc::FiltroMayoria<5> may;
    plc::FiltroIntegrador<8, 6, 2> in;
    plc::MediaMovil<8> mm;
    plc::Exponencial<3> ex;
    plc::Ton ton{4};
    plc::Histeresis his{2867, 2457};
    mm.inicia(0);
    ex.inicia(0);
    long v;
    while (es >> v) {
      long y = 0;
      if (f == "ig") y = ig.paso(v);
      if (f == "may") y = may.paso(v);
      if (f == "int") y = in.paso(v);
      if (f == "mm") y = mm.paso(uint16_t(v));
      if (f == "ex") y = ex.paso(uint16_t(v));
      if (f == "ton") y = ton.paso(v);
      if (f == "his") y = his.paso(uint16_t(v));
      std::printf("%ld ", y);
    }
    std::printf("\n");
  }
  return 0;
}
