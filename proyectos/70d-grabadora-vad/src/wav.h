// Cabecera WAV (RIFF) de 44 bytes, PCM de 16 bits y un canal. Los
// tamaños se escriben al cerrar el archivo, cuando se conocen.
#pragma once
#include <FS.h>

inline void cabeceraWav(File& f, uint32_t fs, uint32_t bytesDatos) {
  auto u32 = [&](uint32_t v) { f.write((const uint8_t*)&v, 4); };
  auto u16 = [&](uint16_t v) { f.write((const uint8_t*)&v, 2); };
  f.seek(0);
  f.write((const uint8_t*)"RIFF", 4);
  u32(36 + bytesDatos);
  f.write((const uint8_t*)"WAVEfmt ", 8);
  u32(16);                              // tamaño del bloque fmt
  u16(1);                               // PCM
  u16(1);                               // un canal
  u32(fs);
  u32(fs * 2);                          // bytes por segundo
  u16(2);                               // bytes por trama
  u16(16);                              // bits por muestra
  f.write((const uint8_t*)"data", 4);
  u32(bytesDatos);
}
