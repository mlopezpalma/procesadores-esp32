// Ejercicio 9 del capítulo 23: tramas UBX con la suma de control de
// la respuesta comprobada. Igual que el ubx.h del proyecto 23e, pero
// esperarAck() calcula Fletcher-8 sobre la respuesta y descarta la
// trama si CK_A o CK_B no coinciden.
#pragma once
#include <Arduino.h>

// Suma Fletcher-8 acumulada byte a byte
struct Fletcher8 {
  uint8_t a = 0, b = 0;
  void anadir(uint8_t x) { a += x; b += a; }
};

inline void enviarUbx(Stream &s, uint8_t clase, uint8_t id,
                      const uint8_t *carga, uint16_t n) {
  uint8_t cab[4] = {clase, id, (uint8_t)(n & 0xFF),
                    (uint8_t)(n >> 8)};
  Fletcher8 ck;
  for (uint8_t b : cab) ck.anadir(b);
  for (uint16_t i = 0; i < n; i++) ck.anadir(carga[i]);
  s.write(0xB5);
  s.write(0x62);
  s.write(cab, 4);
  s.write(carga, n);
  s.write(ck.a);
  s.write(ck.b);
}

// 1 = ACK, 0 = NAK, -1 = nada, -2 = llegó con la suma mal
inline int esperarAck(Stream &s, uint8_t clase, uint8_t id,
                      uint32_t espera_ms = 500) {
  const uint8_t patron[] = {0xB5, 0x62, 0x05};
  uint8_t pos = 0, trama[7];
  uint32_t t0 = millis();
  while (millis() - t0 < espera_ms) {
    if (!s.available()) continue;
    uint8_t b = s.read();
    if (pos < 3) {
      pos = (b == patron[pos]) ? pos + 1 : (b == 0xB5 ? 1 : 0);
      continue;
    }
    trama[pos - 3] = b;   // ID, long. (2), carga (2), CK_A, CK_B
    if (++pos < 3 + 7) continue;
    pos = 0;
    Fletcher8 ck;
    ck.anadir(0x05);                     // la clase ACK también cuenta
    for (int i = 0; i < 5; i++) ck.anadir(trama[i]);
    if (ck.a != trama[5] || ck.b != trama[6]) return -2;
    if (trama[3] == clase && trama[4] == id) {
      return trama[0] == 0x01 ? 1 : 0;
    }
  }
  return -1;
}
