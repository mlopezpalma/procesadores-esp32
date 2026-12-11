// Arnés de prueba en el PC para lineas.h del proyecto 61a: imprime
// unas líneas que test_series.py compara con el codificador Python.
#include <cstdio>
#include "lineas.h"

int main() {
  Linea a;
  a.medida("ambiente");
  a.etiqueta("placa", "a1b2c3");
  a.etiqueta("sala", "sala de estar");
  a.campo("temp", 21.53, 2);
  a.campo("hum", 48.2, 1);
  a.campoEntero("rssi", -61);
  a.marca(1764766800);
  std::puts(a.c_str());

  Linea b;
  b.medida("m,x");
  b.etiqueta("k=1", "v,2");
  b.campoTexto("nota", "di \"a\" \\ b");
  b.campoBool("ok", true);
  b.marca(5);
  std::puts(b.c_str());

  Linea<16> c;                   // búfer pequeño a propósito
  c.medida("medida_larguisima");
  c.campo("v", 1.0, 1);
  std::puts(c.ok() ? c.c_str() : "DESBORDA");
  return 0;
}
