// Pines de la luz 74b: la puerta del MOSFET de la tira y el botón.
#pragma once
#include <cstdint>

#if CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_PWM = 18;   // puerta del AO3400A por 100 Ω
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_PWM = 22;
#endif
constexpr uint8_t PIN_BOTON = 9;  // BOOT: corta, conmuta; 10 s, fábrica
