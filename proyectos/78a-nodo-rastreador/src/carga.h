// Carga útil de 11 bytes del rastreador, en big endian. La misma que
// python/rastreador/carga.py y que web/lora/decodificador_ttn_78.js:
//   0-2 latitud int24 (lat·2^23/90)
//   3-5 longitud int24 (lon·2^23/180)
//   6-7 altitud int16 (m)              8   velocidad uint8 (km/h)
//   9   batería uint8 ((mV-2000)/10)   10  banderas
// Banderas: bit0 fijo, bit1 fuera de la valla, bit2 en movimiento,
// bit3 alarma, bits 4-7 satélites (máximo 15). C++ sin Arduino.
#pragma once
#include <math.h>
#include <stdint.h>

namespace rastreo {

constexpr int LARGO = 11;
enum Bandera : uint8_t {
  FIJO = 1, FUERA = 2, MOVIMIENTO = 4, ALARMA = 8
};

inline int32_t recorta(double x, int32_t lo, int32_t hi) {
  const double r = x < 0 ? -floor(-x + 0.5) : floor(x + 0.5);
  return r < lo ? lo : (r > hi ? hi : int32_t(r));
}

inline void poner(uint8_t* p, int32_t v, int n) {  // big endian
  for (int i = n - 1; i >= 0; i--, v >>= 8) p[i] = uint8_t(v & 0xFF);
}

inline void codificar(double lat, double lon, double altM,
                      double velKmh,
                      int batMv, uint8_t banderas, int sats,
                      uint8_t out[LARGO]) {
  const int32_t M = (1 << 23) - 1;
  poner(out, recorta(lat * (1 << 23) / 90.0, -M, M), 3);
  poner(out + 3, recorta(lon * (1 << 23) / 180.0, -M, M), 3);
  poner(out + 6, recorta(altM, -32768, 32767), 2);
  out[8] = uint8_t(recorta(velKmh, 0, 255));
  const int b = (batMv - 2000) / 10;
  out[9] = uint8_t(b < 0 ? 0 : (b > 255 ? 255 : b));
  out[10] = uint8_t((banderas & 0x0F) | ((sats > 15 ? 15 : sats) << 4));
}

}  // namespace rastreo
