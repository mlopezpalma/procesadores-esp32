// Arnés de PC para provision.h (proyecto 80a): una línea por stdin,
// una respuesta por stdout: TIPO|clave|valor en hex|error
#include <cstdio>
#include <string>
#include <iostream>
#include "provision.h"

int main() {
  static const char* NOMBRE[] = {"NADA", "PON", "LEE", "BORRA",
                                 "DEMO", "ESTADO", "ERROR"};
  std::string l;
  while (std::getline(std::cin, l)) {
    Orden o;
    interpretar(l.c_str(), o);
    std::printf("%s|%s|", NOMBRE[(int)o.tipo], o.clave);
    for (size_t i = 0; i < o.n; i++) std::printf("%02x", o.valor[i]);
    std::printf("|%s\n", o.error);
  }
}
