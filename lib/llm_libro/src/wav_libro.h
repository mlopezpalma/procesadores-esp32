// wav_libro.h — cabecera WAV (RIFF) para PCM de 16 bits y mono
// (capítulo 71, proyecto 71e). La escribe el ESP32 delante de su
// grabación y la lee de la respuesta de la pasarela para saber cuántas
// muestras mandar al amplificador. Formato: 44 bytes, little-endian
// (RIFF/WAVE con un bloque «fmt » de 16 bytes y un bloque «data»).
// No depende de Arduino: las pruebas la compilan con g++.
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>

namespace wav {

constexpr size_t CABECERA = 44;

inline void pon16(uint8_t* p, uint16_t v) {
  p[0] = uint8_t(v);
  p[1] = uint8_t(v >> 8);
}
inline void pon32(uint8_t* p, uint32_t v) {
  for (int i = 0; i < 4; i++) p[i] = uint8_t(v >> (8 * i));
}
inline uint32_t lee32(const uint8_t* p) {
  return p[0] | p[1] << 8 | p[2] << 16 | uint32_t(p[3]) << 24;
}

// Escribe los 44 bytes para «muestras» muestras a «fs» Hz.
inline void escribir(uint8_t* c, uint32_t muestras, uint32_t fs) {
  uint32_t datos = muestras * 2;
  memcpy(c, "RIFF", 4);
  pon32(c + 4, 36 + datos);
  memcpy(c + 8, "WAVEfmt ", 8);
  pon32(c + 16, 16);       // tamaño del bloque fmt
  pon16(c + 20, 1);        // PCM
  pon16(c + 22, 1);        // mono
  pon32(c + 24, fs);
  pon32(c + 28, fs * 2);   // bytes por segundo
  pon16(c + 32, 2);        // bytes por muestra
  pon16(c + 34, 16);       // bits
  memcpy(c + 36, "data", 4);
  pon32(c + 40, datos);
}

struct Formato {
  uint32_t fs;
  uint32_t bytes_datos;
};

// Lee la cabecera de 44 bytes. Devuelve false si no es PCM mono de
// 16 bits con el bloque «data» justo detrás de «fmt ».
inline bool leer(const uint8_t* c, Formato& f) {
  if (memcmp(c, "RIFF", 4) || memcmp(c + 8, "WAVEfmt ", 8))
    return false;
  if (lee32(c + 16) != 16 || c[20] != 1 || c[22] != 1 || c[34] != 16)
    return false;
  if (memcmp(c + 36, "data", 4)) return false;
  f.fs = lee32(c + 24);
  f.bytes_datos = lee32(c + 40);
  return true;
}

}  // namespace wav
