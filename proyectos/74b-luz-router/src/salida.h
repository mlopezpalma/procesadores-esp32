// La salida de la luz 74b: nivel ZCL (0…254) → PWM con corrección
// gamma, y el último estado guardado en NVS para el próximo arranque.
#pragma once
#include <Arduino.h>

namespace salida {
void iniciar(bool& estado, uint8_t& nivel);  // lee NVS y aplica
void aplicar(bool estado, uint8_t nivel);    // PWM ya, NVS luego
void atender();                              // en loop(): guarda
uint16_t ciclo(uint8_t nivel);               // nivel → cuentas PWM
}  // namespace salida
