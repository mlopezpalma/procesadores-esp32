// Capítulo 11c — Dos dispositivos en el mismo bus, sin bibliotecas
// BME280 (0x76) da la temperatura; MPU6050 (0x68), la aceleración.
// Cada segundo alterna 100 kHz y 400 kHz y mide cuánto tarda la
// lectura de los 14 bytes del MPU6050, para compararla con el
// cálculo del capítulo.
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
constexpr uint8_t DIR_BME = 0x76;   // SDO a GND (0x77 con SDO a 3V3)
constexpr uint8_t DIR_MPU = 0x68;   // AD0 a GND (0x69 con AD0 a 3V3)

uint16_t digT1;                     // calibración del BME280
int16_t digT2, digT3;

bool iniciarBME() {
  uint8_t id = 0, c[6];
  leerRegistros(DIR_BME, 0xD0, &id, 1);   // 0x60 = BME280
  if (id != 0x60) return false;
  leerRegistros(DIR_BME, 0x88, c, 6);     // dig_T1..dig_T3 (LE)
  digT1 = c[0] | (c[1] << 8);
  digT2 = (int16_t)(c[2] | (c[3] << 8));
  digT3 = (int16_t)(c[4] | (c[5] << 8));
  // ctrl_meas: sobremuestreo x1 de T y P, modo normal
  return escribirRegistro(DIR_BME, 0xF4, 0x27) == 0;
}

// Temperatura en centésimas de grado (hoja de datos de Bosch)
int32_t temperaturaBME() {
  uint8_t b[3];
  if (leerRegistros(DIR_BME, 0xFA, b, 3) != 3) return INT32_MIN;
  int32_t adc = (b[0] << 12) | (b[1] << 4) | (b[2] >> 4);
  int32_t v1 = (((adc >> 3) - ((int32_t)digT1 << 1)) * digT2) >> 11;
  int32_t d = (adc >> 4) - (int32_t)digT1;
  int32_t v2 = (((d * d) >> 12) * digT3) >> 14;
  return ((v1 + v2) * 5 + 128) >> 8;
}

bool iniciarMPU() {
  uint8_t id = 0;
  leerRegistros(DIR_MPU, 0x75, &id, 1);   // WHO_AM_I = 0x68
  if (id != 0x68) return false;
  return escribirRegistro(DIR_MPU, 0x6B, 0x00) == 0;  // despierta
}

int16_t be16(const uint8_t *p) { return (int16_t)(p[0] << 8 | p[1]); }

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  Wire.setTimeOut(20);
  Serial.printf("BME280: %s\n", iniciarBME() ? "listo" : "NO");
  Serial.printf("MPU6050: %s\n", iniciarMPU() ? "listo" : "NO");
}

void loop() {
  static bool rapido = false;
  rapido = !rapido;
  Wire.setClock(rapido ? 400000 : 100000);

  uint8_t m[14];                          // ax ay az t gx gy gz
  uint32_t t0 = micros();
  size_t n = leerRegistros(DIR_MPU, 0x3B, m, sizeof m);
  uint32_t dt = micros() - t0;
  int32_t tc = temperaturaBME();

  Serial.printf("%u kHz: 14 bytes en %lu us | ",
                rapido ? 400 : 100, (unsigned long)dt);
  if (n == sizeof m) {
    Serial.printf("a = %.2f %.2f %.2f g | ", be16(m) / 16384.0,
                  be16(m + 2) / 16384.0, be16(m + 4) / 16384.0);
  }
  if (tc != INT32_MIN) Serial.printf("T = %.2f C", tc / 100.0);
  Serial.println();
  delay(1000);
}
