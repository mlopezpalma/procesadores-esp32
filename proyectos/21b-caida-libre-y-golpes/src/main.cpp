// Capítulo 21, proyecto 21b — Caída libre y golpes con las
// interrupciones del propio ADXL345. El sensor compara cada muestra
// con los umbrales y levanta su pin INT1; el ESP32 solo atiende la
// interrupción. Con la caída y el golpe estima la altura: h = g·t²/2.
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_ADXL345_U.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#else  // C3 y C6: el 8 y el 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif
#if CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_INT1 = 2;  // en el C6, el 4 es pin de arranque
#else
constexpr int PIN_INT1 = 4;  // INT1 del ADXL345
#endif

// Registros del ADXL345 (hoja de datos, tabla de registros)
constexpr uint8_t THRESH_TAP = 0x1D, DUR = 0x21, THRESH_FF = 0x28;
constexpr uint8_t TIME_FF = 0x29, TAP_AXES = 0x2A;
constexpr uint8_t INT_ENABLE = 0x2E, INT_MAP = 0x2F;
constexpr uint8_t INT_SOURCE = 0x30;
constexpr uint8_t BIT_TAP = 0x40, BIT_FF = 0x04;  // en INT_*
// Escalas: 62,5 mg/LSB en los umbrales, 5 ms/LSB en TIME_FF y
// 625 µs/LSB en DUR.
constexpr uint8_t UMBRAL_FF = 7;    // 7·62,5 mg ≈ 0,44 g
constexpr uint8_t TIEMPO_FF = 20;   // 20·5 ms = 100 ms
constexpr uint8_t UMBRAL_TAP = 48;  // 48·62,5 mg = 3 g
constexpr uint8_t DURACION = 16;    // 16·625 µs = 10 ms

Adafruit_ADXL345_Unified adxl(345);
volatile bool aviso = false;
uint32_t tCaida = 0;  // instante en que saltó la caída libre (ms)

static void IRAM_ATTR alInt1() { aviso = true; }

void setup() {
  Serial.begin(115200);
  delay(1000);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!adxl.begin(0x53)) {
    Serial.println("ADXL345: no contesta en 0x53");
    while (true) delay(1000);
  }
  adxl.setRange(ADXL345_RANGE_16_G);         // los golpes pasan de 2 g
  adxl.setDataRate(ADXL345_DATARATE_400_HZ);
  adxl.writeRegister(THRESH_FF, UMBRAL_FF);
  adxl.writeRegister(TIME_FF, TIEMPO_FF);
  adxl.writeRegister(THRESH_TAP, UMBRAL_TAP);
  adxl.writeRegister(DUR, DURACION);
  adxl.writeRegister(TAP_AXES, 0x07);        // golpe en x, y o z
  adxl.writeRegister(INT_MAP, 0x00);         // todo a INT1
  adxl.writeRegister(INT_ENABLE, BIT_TAP | BIT_FF);
  adxl.readRegister(INT_SOURCE);             // borra lo pendiente
  pinMode(PIN_INT1, INPUT);
  attachInterrupt(PIN_INT1, alInt1, RISING);
  Serial.println("Listo: deja caer la placa sobre un cojín");
}

void loop() {
  if (!aviso && digitalRead(PIN_INT1) == LOW) return;
  aviso = false;
  uint8_t fuente = adxl.readRegister(INT_SOURCE);  // y la borra
  uint32_t ahora = millis();
  if (fuente & BIT_FF) {
    tCaida = ahora;
    Serial.printf("%lu ms: CAÍDA LIBRE\n", (unsigned long)ahora);
  }
  if (fuente & BIT_TAP) {
    Serial.printf("%lu ms: GOLPE\n", (unsigned long)ahora);
    if (tCaida && ahora - tCaida < 2000) {
      // la caída empezó TIEMPO_FF·5 ms antes de que saltara el aviso
      float t = (ahora - tCaida + TIEMPO_FF * 5) / 1000.0f;
      Serial.printf("  caída de %.0f ms: altura ≈ %.0f cm\n",
                    t * 1000, 0.5f * 9.81f * t * t * 100);
      tCaida = 0;
    }
  }
}
