// Capítulo 22, proyecto 22e — HLK-LD2450: hasta tres blancos con su
// posición (x, y) en mm y su velocidad radial en cm/s. Decodifica las
// tramas con include/ld2450_trama.h y calcula distancia y ángulo.
#include <Arduino.h>
#include "ld2450_trama.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX = 26, PIN_TX = 27;  // RX del ESP32 ← TX del radar
#elif CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX = 4, PIN_TX = 5;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RX = 18, PIN_TX = 17;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX = 6, PIN_TX = 7;
#else  // H2
constexpr int PIN_RX = 10, PIN_TX = 11;
#endif
constexpr uint32_t BAUDIOS = 256000;  // por defecto, según Hi-Link

ld2450::Lector lector;

void setup() {
  Serial.begin(115200);
  Serial1.begin(BAUDIOS, SERIAL_8N1, PIN_RX, PIN_TX);
}

void loop() {
  while (Serial1.available()) {
    if (!lector.meter(Serial1.read())) continue;
    static uint32_t ultimo = 0;
    if (millis() - ultimo < 200) continue;  // 5 informes por segundo
    ultimo = millis();
    int n = 0;
    for (int k = 0; k < 3; k++) {
      const ld2450::Blanco& b = lector.blancos[k];
      if (!b.valido) continue;
      float d = sqrtf(float(b.x) * b.x + float(b.y) * b.y);
      float ang = degrees(atan2f(b.x, b.y));  // 0° = de frente
      Serial.printf("blanco %d: x %5d mm  y %5d mm  d %5.0f mm  "
                    "%+5.1f°  v %+4d cm/s\n", k + 1, b.x, b.y, d, ang,
                    b.v);
      n++;
    }
    if (n == 0) Serial.println("nadie");
  }
}
