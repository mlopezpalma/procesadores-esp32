// Cabecera WAV (RIFF) de 44 bytes para PCM de 16 bits, mono: los
// campos RIFF y data llevan el tamaño, que se escribe al terminar.
#pragma once
#include <FS.h>

inline void cabeceraWav(File& f, uint32_t fs, uint32_t bytesDatos) {
  auto u32 = [&](uint32_t v) { f.write((const uint8_t*)&v, 4); };
  auto u16 = [&](uint16_t v) { f.write((const uint8_t*)&v, 2); };
  f.seek(0);
  f.write((const uint8_t*)"RIFF", 4);
  u32(36 + bytesDatos);                 // lo que queda del archivo
  f.write((const uint8_t*)"WAVEfmt ", 8);
  u32(16);                              // tamaño del bloque fmt
  u16(1);                               // PCM sin comprimir
  u16(1);                               // un canal
  u32(fs);
  u32(fs * 2);                          // bytes por segundo
  u16(2);                               // bytes por trama
  u16(16);                              // bits por muestra
  f.write((const uint8_t*)"data", 4);
  u32(bytesDatos);
}
