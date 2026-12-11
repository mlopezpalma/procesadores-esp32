// Capítulo 11b — Leer cualquier registro de cualquier dispositivo
// Por defecto lee WHO_AM_I (0x75) de un MPU6050 (0x68), que debe
// valer 0x68. Por el monitor serie se puede pedir otro:
//   "28 00 6"  -> 6 bytes desde el registro 0x00 del 0x28
//   "68 6B 00 w" -> escribe 0x00 en el registro 0x6B del 0x68
#include <Arduino.h>
#include "registros_i2c.h"

// Pines del bus I2C por variante: ninguno es pin de arranque,
// de la flash ni del USB-JTAG (Anexo A y variantes.json)
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21;    // ESP32 DevKit
constexpr int PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8;     // S2-Saola-1 y S3-DevKitC-1
constexpr int PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6;     // C3 y C6: 8 y 9 son de arranque
constexpr int PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12;    // H2-DevKitM-1
constexpr int PIN_SCL = 22;
#endif
constexpr uint32_t FREC_I2C = 100000;   // Hz

uint8_t dispositivo = 0x68;   // MPU6050 con AD0 a 0
uint8_t registro = 0x75;      // WHO_AM_I
unsigned cuantos = 1;

void leerYMostrar() {
  uint8_t buf[32];
  size_t n = leerRegistros(dispositivo, registro, buf, cuantos);
  Serial.printf("0x%02X[0x%02X]:", dispositivo, registro);
  if (n == 0) {
    Serial.println(" sin respuesta (NACK o bus bloqueado)");
    return;
  }
  for (size_t i = 0; i < n; i++) Serial.printf(" %02X", buf[i]);
  Serial.println();
}

void atenderOrden() {
  String linea = Serial.readStringUntil('\n');
  unsigned d, r, v;
  char w = 0;
  int campos = sscanf(linea.c_str(), "%x %x %x %c", &d, &r, &v, &w);
  if (campos == 4 && w == 'w') {
    uint8_t e = escribirRegistro(d, r, v);
    Serial.printf("escritura: codigo %u\n", e);
  } else if (campos >= 3) {
    dispositivo = d;
    registro = r;
    cuantos = constrain(v, 1u, 32u);   // v se lee en hexadecimal
  } else {
    Serial.println("formato: DD RR N  o  DD RR VV w (hex)");
  }
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(50);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, FREC_I2C);
  Wire.setTimeOut(20);
}

void loop() {
  if (Serial.available()) atenderOrden();
  leerYMostrar();
  delay(2000);
}
