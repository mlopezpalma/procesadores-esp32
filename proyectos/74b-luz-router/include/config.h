// Parámetros de la luz 74b. La frecuencia, los bits y la curva salen
// del capítulo (calculos/cap74.py).
#pragma once
#include <cstdint>

constexpr uint8_t EP_LUZ = 10;
constexpr uint32_t PWM_HZ = 20000;     // fuera del oído y sin parpadeo
constexpr uint8_t PWM_BITS = 10;       // 0…1023
constexpr float GAMMA = 2.2f;          // nivel ZCL → brillo percibido
constexpr uint32_t GUARDAR_TRAS_MS = 2000;  // NVS: tras 2 s quieta
constexpr uint32_t FABRICA_MS = 10000;
