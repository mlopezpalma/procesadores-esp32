// Lectura directa del XPT2046: X, Y, Z1 y Z2 con su orden de control.
// Byte de control (hoja de datos): S A2 A1 A0 MODE SER/DFR PD1 PD0.
#pragma once
#include <Arduino.h>
#include <SPI.h>
#include <algorithm>

class Xpt2046 {
  SPIClass& spi;
  int8_t cs;
  uint32_t hz;

  // Una conversión de 12 bits: manda la orden y lee 16 bits.
  uint16_t leer(uint8_t orden) {
    spi.transfer(orden);
    uint16_t r = spi.transfer16(0);
    return (r >> 3) & 0x0FFF;
  }
  // Mediana de 5 lecturas: quita los picos del panel resistivo.
  uint16_t mediana(uint8_t orden) {
    uint16_t v[5];
    for (auto& x : v) x = leer(orden);
    std::sort(v, v + 5);
    return v[2];
  }

 public:
  struct Lectura { uint16_t x, y, z1, z2; };
  static constexpr uint8_t ORDEN_X = 0xD0;   // A = 101
  static constexpr uint8_t ORDEN_Y = 0x90;   // A = 001
  static constexpr uint8_t ORDEN_Z1 = 0xB0;  // A = 011
  static constexpr uint8_t ORDEN_Z2 = 0xC0;  // A = 100

  Xpt2046(SPIClass& s, int8_t pinCs, uint32_t frecuencia)
      : spi(s), cs(pinCs), hz(frecuencia) {}

  void begin() { pinMode(cs, OUTPUT); digitalWrite(cs, HIGH); }

  Lectura leerTodo() {
    spi.beginTransaction(SPISettings(hz, MSBFIRST, SPI_MODE0));
    digitalWrite(cs, LOW);
    Lectura l;
    l.z1 = mediana(ORDEN_Z1);
    l.z2 = mediana(ORDEN_Z2);
    l.x = mediana(ORDEN_X);
    l.y = mediana(ORDEN_Y);
    leer(0x80);                    // deja PD = 00: PENIRQ activo
    digitalWrite(cs, HIGH);
    spi.endTransaction();
    return l;
  }

  // Resistencia de contacto (ecuación 3 de la hoja de datos).
  // rx: resistencia de la capa X, medida con un polímetro.
  static float resistencia(const Lectura& l, float rx) {
    if (l.z1 == 0) return INFINITY;
    return rx * (l.x / 4096.0f) * ((float)l.z2 / l.z1 - 1.0f);
  }
};
