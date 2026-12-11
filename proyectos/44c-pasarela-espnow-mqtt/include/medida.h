// Carga que envía el sensor 44d y lee la pasarela 44c (12 bytes).
// La misma estructura está en python/espnow/trama.py (MedidaSensor).
#pragma once
#include <stdint.h>

struct __attribute__((packed)) MedidaSensor {
  uint8_t tipo;         // 0x4C ('L')
  uint8_t version;      // 1
  uint32_t secuencia;   // cuenta los despertares
  int16_t tempCent;     // temperatura en centésimas de °C
  uint16_t bateriaMv;   // tensión de la batería, mV (0 = sin medir)
  uint16_t activoMs;    // tiempo despierto en el ciclo anterior
};
static_assert(sizeof(MedidaSensor) == 12, "sin relleno: 12 bytes");
constexpr uint8_t MEDIDA_TIPO = 0x4C, MEDIDA_VERSION = 1;
