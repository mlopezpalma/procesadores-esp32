// Capítulo 11 — Lectura y escritura genérica de registros I2C.
// Casi todos los sensores I2C son un banco de registros: primero
// se escribe el número de registro y después se lee o se escribe.
#pragma once
#include <Wire.h>

// Escribe un byte en un registro. Devuelve el código de
// endTransmission(): 0 = bien, 2 = NACK, 4 = otro, 5 = tiempo.
inline uint8_t escribirRegistro(uint8_t dir, uint8_t reg,
                                uint8_t valor) {
  Wire.beginTransmission(dir);
  Wire.write(reg);
  Wire.write(valor);
  return Wire.endTransmission();       // con STOP
}

// Lee n registros seguidos a partir de reg (el dispositivo
// incrementa el puntero solo). Devuelve los bytes leídos.
inline size_t leerRegistros(uint8_t dir, uint8_t reg,
                            uint8_t *buf, size_t n) {
  Wire.beginTransmission(dir);
  Wire.write(reg);
  // false: sin STOP; la lectura irá tras un START repetido.
  // En el núcleo 3.x la escritura sale dentro de requestFrom().
  Wire.endTransmission(false);
  size_t leidos = Wire.requestFrom((uint16_t)dir, n, true);
  for (size_t i = 0; i < leidos; i++) {
    buf[i] = Wire.read();
  }
  return leidos;                       // 0 = nadie contestó
}
