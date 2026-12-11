// Sensores de la estación 73a: BME280 (T, HR, p), SCD41 o SCD40
// (CO₂), BH1750 (luz) y la tensión de la batería por el ADC.
#pragma once
#include <Arduino.h>

struct Lectura {
  float t = NAN, hr = NAN, p = NAN;  // °C, %, hPa
  float lux = NAN, vbat = NAN;       // lx, V
  int co2 = -1;                      // ppm; -1 = sin dato
};

namespace sensores {
void iniciar(bool primeraVez);  // bus I2C y modo de cada sensor
void lanzar();                  // empieza las conversiones lentas
Lectura leer();                 // recoge todo lo que haya
void pedirCo2(const Lectura& l);  // disparo único para el próximo
}  // namespace sensores
