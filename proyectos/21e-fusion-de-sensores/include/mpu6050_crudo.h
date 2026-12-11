// Lectura directa de un MPU6050 por I2C, sin biblioteca: despertar,
// configurar rango, filtro paso bajo y frecuencia, y leer los 14
// bytes de aceleración, temperatura y giro en una sola transacción.
// Registros y escalas: hoja de datos y mapa de registros del MPU-6050.
#pragma once
#include <Arduino.h>
#include <Wire.h>

namespace mpu {

constexpr uint8_t DIR = 0x68;          // AD0 a GND
constexpr float LSB_G = 16384.0f;      // ±2 g
constexpr float LSB_DPS = 131.0f;      // ±250 °/s

inline bool escribir(uint8_t reg, uint8_t valor) {
  Wire.beginTransmission(DIR);
  Wire.write(reg);
  Wire.write(valor);
  return Wire.endTransmission() == 0;
}

// dlpf: 0..6 (registro CONFIG); divisor: SMPLRT_DIV. La frecuencia
// de salida es 1 kHz/(1 + divisor) con el filtro activo (dlpf ≥ 1).
inline bool iniciar(uint8_t dlpf, uint8_t divisor) {
  return escribir(0x6B, 0x01) &&     // despierta; reloj del giro X
         escribir(0x1A, dlpf) &&     // CONFIG: filtro paso bajo
         escribir(0x19, divisor) &&  // SMPLRT_DIV
         escribir(0x1B, 0x00) &&     // GYRO_CONFIG: ±250 °/s
         escribir(0x1C, 0x00);       // ACCEL_CONFIG: ±2 g
}

// a en g, g en °/s. Devuelve false si el bus falla.
inline bool leer(float a[3], float g[3]) {
  Wire.beginTransmission(DIR);
  Wire.write(0x3B);                  // ACCEL_XOUT_H
  Wire.endTransmission(false);
  if (Wire.requestFrom(DIR, (uint8_t)14) != 14) return false;
  int16_t v[7];
  for (int i = 0; i < 7; i++) {      // big endian: byte alto primero
    uint8_t alto = Wire.read();
    v[i] = int16_t((alto << 8) | Wire.read());
  }
  for (int k = 0; k < 3; k++) {
    a[k] = v[k] / LSB_G;
    g[k] = v[4 + k] / LSB_DPS;       // v[3] es la temperatura
  }
  return true;
}

}  // namespace mpu
