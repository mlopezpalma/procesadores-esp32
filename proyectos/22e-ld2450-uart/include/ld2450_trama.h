// Decodificador de las tramas UART del HLK-LD2450, byte a byte.
// Trama: AA FF 03 00 | 3 blancos × 8 B | 55 CC (protocolo V1.02).
// Cada blanco: x (mm), y (mm), velocidad (cm/s), resolución (mm), en
// little endian y con signo y magnitud: bit 15 = 1 → positivo.
// C++ puro: lo compila también la prueba de python/tests en el PC.
#pragma once
#include <cstdint>

namespace ld2450 {

constexpr uint8_t CAB[4] = {0xAA, 0xFF, 0x03, 0x00};
constexpr int LARGO = 30;

struct Blanco {
  bool valido;
  int16_t x, y, v;       // mm, mm, cm/s
  uint16_t resolucion;   // mm
};

// Signo y magnitud del LD2450 (no es complemento a dos).
inline int16_t conSigno(uint16_t v) {
  int16_t m = int16_t(v & 0x7FFF);
  return (v & 0x8000) ? m : int16_t(-m);
}

class Lector {
 public:
  Blanco blancos[3]{};

  bool meter(uint8_t b) {
    if (n_ < 4 && b != CAB[n_]) {      // buscando la cabecera
      n_ = (b == CAB[0]) ? 1 : 0;
      if (n_) buf_[0] = b;
      return false;
    }
    buf_[n_++] = b;
    if (n_ < LARGO) return false;
    n_ = 0;
    if (buf_[28] != 0x55 || buf_[29] != 0xCC) return false;
    for (int k = 0; k < 3; k++) {
      const uint8_t* p = buf_ + 4 + 8 * k;
      uint16_t x = p[0] | (p[1] << 8), y = p[2] | (p[3] << 8);
      uint16_t v = p[4] | (p[5] << 8), r = p[6] | (p[7] << 8);
      Blanco& bl = blancos[k];
      bl.valido = (x | y | v | r) != 0;
      bl.x = conSigno(x);
      bl.y = conSigno(y);
      bl.v = conSigno(v);
      bl.resolucion = r;
    }
    return true;
  }

 private:
  uint8_t buf_[LARGO];
  int n_ = 0;
};

}  // namespace ld2450
