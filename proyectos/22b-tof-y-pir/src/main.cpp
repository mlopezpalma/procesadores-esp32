// Capítulo 22, proyecto 22b — Presencia y distancia: el PIR detecta
// que alguien entra (radiación infrarroja que cambia) y despierta al
// VL53L0X, que mide la distancia por tiempo de vuelo de la luz. Sin
// nadie delante, el láser se para para ahorrar energía.
#include <Arduino.h>
#include <Wire.h>
#include <VL53L0X.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22, PIN_PIR = 27;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9, PIN_PIR = 4;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22, PIN_PIR = 4;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7, PIN_PIR = 2;
#else  // C3
constexpr int PIN_SDA = 6, PIN_SCL = 7, PIN_PIR = 4;
#endif
constexpr uint32_t PRESUPUESTO_US = 33000;  // tiempo por medida

VL53L0X tof;
bool midiendo = false;

void setup() {
  Serial.begin(115200);
  delay(1000);
  pinMode(PIN_PIR, INPUT);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  tof.setBus(&Wire);
  tof.setTimeout(100);
  if (!tof.init()) {  // dirección 0x29
    Serial.println("VL53L0X: no contesta en 0x29");
    while (true) delay(1000);
  }
  tof.setMeasurementTimingBudget(PRESUPUESTO_US);
  Serial.println("Esperando al PIR (tarda en estabilizarse)...");
}

void loop() {
  bool hayAlguien = digitalRead(PIN_PIR);
  if (hayAlguien && !midiendo) {
    tof.startContinuous();
    midiendo = true;
    Serial.println("PIR: presencia; láser en marcha");
  } else if (!hayAlguien && midiendo) {
    tof.stopContinuous();
    midiendo = false;
    Serial.println("PIR: nadie; láser parado");
  }
  if (!midiendo) return;
  uint16_t mm = tof.readRangeContinuousMillimeters();
  if (tof.timeoutOccurred()) {
    Serial.println("ToF: tiempo agotado");
  } else if (mm >= 8190) {
    Serial.println("ToF: fuera de alcance");
  } else {
    Serial.printf("distancia %u mm\n", mm);
  }
}
