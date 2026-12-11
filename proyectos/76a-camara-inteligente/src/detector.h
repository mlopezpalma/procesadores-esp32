// detector.h — la red de personas de 68b detrás de dos funciones.
#pragma once
#include <stdint.h>

namespace detector {
constexpr int LADO = 96;          // entrada: 96 × 96 en gris
bool iniciar();                   // false si no cabe la arena
// Probabilidad de persona (0…1) de una imagen LADO × LADO en gris.
float probabilidad(const uint8_t* gris);
}  // namespace detector
