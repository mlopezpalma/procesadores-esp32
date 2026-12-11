// Ejercicio 36.13 — Prueba en placa de calcularAfinMC con cinco
// puntos del panel modelo del libro (cuatro esquinas y centro).
// Debe imprimir los mismos coeficientes que afin_minimos_cuadrados
// de python/tactil/calibracion.py con esos puntos.
#include <Arduino.h>
#include "calibracion_mc.h"

// Píxeles y lecturas crudas de PanelSimulado (redondeadas a 0,1)
const float xs[5] = {32, 288, 32, 288, 160};
const float ys[5] = {24, 24, 216, 216, 120};
const float xr[5] = {554.5f, 3513.5f, 612.6f, 3571.6f, 2063.0f};
const float yr[5] = {3551.5f, 3652.0f, 672.4f, 773.0f, 2162.2f};

void setup() {
  Serial.begin(115200);
  Afin k;
  if (calcularAfinMC(5, xr, yr, xs, ys, k)) {
    Serial.printf("a %.5f b %.5f c %.1f d %.5f e %.5f f %.1f\n",
                  k.a, k.b, k.c, k.d, k.e, k.f);
  }
}

void loop() {}
