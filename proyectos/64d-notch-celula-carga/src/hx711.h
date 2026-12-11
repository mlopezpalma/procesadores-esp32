// Lectura del HX711 sin biblioteca: 24 bits en complemento a dos por
// un bus serie de dos hilos (DOUT y PD_SCK) y un pulso más para elegir
// el canal A con ganancia 128 en la conversión siguiente (hoja de
// datos de Avia Semiconductor). Con RATE a VCC da 80 muestras/s.
#pragma once
#include <Arduino.h>

class HX711 {
 public:
  void inicia(int dout, int sck) {
    dout_ = dout;
    sck_ = sck;
    pinMode(dout_, INPUT);
    pinMode(sck_, OUTPUT);
    digitalWrite(sck_, LOW);   // SCK alto mucho tiempo lo apaga
  }
  // DOUT baja cuando hay un dato nuevo
  bool listo() const { return digitalRead(dout_) == LOW; }
  int32_t lee() {
    uint32_t v = 0;
    noInterrupts();                   // que nada alargue un pulso
    for (int i = 0; i < 25; i++) {    // 24 bits + 1: canal A, x128
      digitalWrite(sck_, HIGH);
      delayMicroseconds(1);
      if (i < 24) v = (v << 1) | digitalRead(dout_);
      digitalWrite(sck_, LOW);
      delayMicroseconds(1);
    }
    interrupts();
    return (int32_t)(v << 8) >> 8;    // extiende el signo de 24 bits
  }

 private:
  int dout_ = -1, sck_ = -1;
};
