// Tramas UBX de u-blox hechas a mano (capítulo 23).
// Formato: 0xB5 0x62, clase, ID, longitud de la carga (2 bytes,
// little endian), carga y suma de control Fletcher de 8 bits
// (CK_A, CK_B) calculada desde la clase hasta el final de la carga.
#pragma once
#include <Arduino.h>

// Envía una trama UBX completa por el puerto indicado.
inline void enviarUbx(Stream &s, uint8_t clase, uint8_t id,
                      const uint8_t *carga, uint16_t n) {
  uint8_t cab[4] = {clase, id, (uint8_t)(n & 0xFF),
                    (uint8_t)(n >> 8)};
  uint8_t ckA = 0, ckB = 0;
  for (uint8_t b : cab) { ckA += b; ckB += ckA; }       // Fletcher-8
  for (uint16_t i = 0; i < n; i++) { ckA += carga[i]; ckB += ckA; }
  s.write(0xB5);
  s.write(0x62);
  s.write(cab, 4);
  s.write(carga, n);
  s.write(ckA);
  s.write(ckB);
}

// Espera UBX-ACK-ACK (05 01) o UBX-ACK-NAK (05 00) de la orden
// (clase, id). Devuelve 1 si ACK, 0 si NAK y -1 si no llega nada.
// Ignora las frases NMEA que lleguen mezcladas.
inline int esperarAck(Stream &s, uint8_t clase, uint8_t id,
                      uint32_t espera_ms = 500) {
  const uint8_t patron[] = {0xB5, 0x62, 0x05};
  uint8_t pos = 0, trama[7];
  uint32_t t0 = millis();
  while (millis() - t0 < espera_ms) {
    if (!s.available()) continue;
    uint8_t b = s.read();
    if (pos < 3) {                       // sincroniza con B5 62 05
      pos = (b == patron[pos]) ? pos + 1 : (b == 0xB5 ? 1 : 0);
      continue;
    }
    trama[pos - 3] = b;                  // ID, long. (2), carga (2)…
    if (++pos == 3 + 7) {                // …y suma de control (2)
      bool esLaNuestra = trama[3] == clase && trama[4] == id;
      if (esLaNuestra) return trama[0] == 0x01 ? 1 : 0;
      pos = 0;
    }
  }
  return -1;
}
