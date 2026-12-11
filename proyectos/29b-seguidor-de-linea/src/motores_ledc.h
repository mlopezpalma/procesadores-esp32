// Motor de continua con un puente de dos entradas (DRV8833, TB6612)
// movido con el LEDC: una entrada lleva el PWM y la otra va a 0
// (decaimiento rápido). Sin tiempo muerto ni MCPWM: vale en todas
// las variantes, también en S2 y C3. API del núcleo 3.x.
#pragma once
#include <Arduino.h>

class MotorLedc {
 public:
  void iniciar(int pin1, int pin2, uint32_t frecHz = 20000,
               uint8_t bits = 10) {
    p1_ = pin1;
    p2_ = pin2;
    max_ = (1u << bits) - 1;
    ledcAttach(p1_, frecHz, bits);  // 3.x: pin, frecuencia, bits
    ledcAttach(p2_, frecHz, bits);
    fijar(0);
  }
  // ciclo entre -1 (atrás a tope) y +1 (adelante a tope)
  void fijar(float ciclo) {
    ciclo = constrain(ciclo, -1.0f, 1.0f);
    const uint32_t d = lroundf(fabsf(ciclo) * max_);
    ledcWrite(ciclo >= 0 ? p1_ : p2_, d);
    ledcWrite(ciclo >= 0 ? p2_ : p1_, 0);
  }

 private:
  int p1_ = -1, p2_ = -1;
  uint32_t max_ = 1023;
};
