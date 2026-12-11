// Ejercicio 36.10 — Pellizco con dos dedos (GT911 u otro táctil
// multipunto) leído con bb_captouch: zoom = distancia actual /
// distancia al poner el segundo dedo.
#include <Arduino.h>
#include <bb_captouch.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int8_t SDA_T = 21, SCL_T = 22, INT_T = 4, RST_T = 5;
#else
constexpr int8_t SDA_T = 8, SCL_T = 9, INT_T = 4, RST_T = 5;
#endif

BBCapTouch tactil;
float d0 = 0;                         // distancia de referencia

float distancia(const TOUCHINFO& t) {
  const float dx = (float)t.x[1] - t.x[0];
  const float dy = (float)t.y[1] - t.y[0];
  return sqrtf(dx * dx + dy * dy);
}

void setup() {
  Serial.begin(115200);
  tactil.init(SDA_T, SCL_T, RST_T, INT_T, 400000);
}

void loop() {
  TOUCHINFO ti{};
  const bool hay = tactil.getSamples(&ti);
  if (hay && ti.count >= 2) {
    const float d = distancia(ti);
    if (d0 == 0) d0 = max(d, 1.0f);   // empieza el pellizco
    Serial.printf("zoom %.2f\n", d / d0);
  } else if (!hay || ti.count < 2) {
    d0 = 0;                           // se levantó un dedo
  }
  delay(20);
}
