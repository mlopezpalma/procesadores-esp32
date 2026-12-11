// Capítulo 36 — Táctil capacitivo por I2C (FT6236, CST816 o GT911)
// con bb_captouch: detecta el controlador, lee hasta 5 dedos al
// bajar INT y reconoce gestos del primero. Salida por el monitor.
#include <Arduino.h>
#include <bb_captouch.h>
#include "gestos.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int8_t SDA_T = 21, SCL_T = 22, INT_T = 4, RST_T = 5;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int8_t SDA_T = 8, SCL_T = 9, INT_T = 4, RST_T = 5;
#else  // C3, C6 y H2
constexpr int8_t SDA_T = 6, SCL_T = 7, INT_T = 4, RST_T = 5;
#endif

BBCapTouch tactil;
Gestos gestos;
volatile bool hayDatos = false;      // lo pone la interrupción
const char* TIPO[] = {"desconocido", "FT6x36", "GT911", "CST8xx",
                      "CST226", "MXT144", "AXS15231", "TMA445",
                      "SPD2010", "CHSC6540", "CST328"};
const char* NOMBRE[] = {"nada", "toque", "larga", "arrastre",
                        "izquierda", "derecha", "arriba", "abajo"};

void IRAM_ATTR alBajarInt() { hayDatos = true; }

void setup() {
  Serial.begin(115200);
  delay(500);
  if (tactil.init(SDA_T, SCL_T, RST_T, INT_T, 400000) != CT_SUCCESS) {
    Serial.println("No responde ningún controlador táctil");
    while (true) delay(1000);
  }
  const int tipo = tactil.sensorType();
  Serial.printf("Controlador: %s\n", tipo < 11 ? TIPO[tipo] : "?");
  attachInterrupt(INT_T, alBajarInt, FALLING);
}

void loop() {
  static uint32_t tPrevio = 0;
  const uint32_t ahora = millis();
  if (ahora - tPrevio < 10) return;
  tPrevio = ahora;
  TOUCHINFO ti{};
  // El CST816 duerme sin dedo y no contesta: solo se lee con INT.
  bool toca = false;
  if (hayDatos || digitalRead(INT_T) == LOW) {
    hayDatos = false;
    toca = tactil.getSamples(&ti) && ti.count > 0;
  }
  const Gesto g = gestos.actualizar(ahora, toca, ti.x[0], ti.y[0]);
  if (toca && ti.count > 1) {
    Serial.printf("%d dedos: (%u,%u) (%u,%u)\n", ti.count, ti.x[0],
                  ti.y[0], ti.x[1], ti.y[1]);
  }
  if (g != NADA && g != ARRASTRE) {
    Serial.printf("%lu ms  %s en (%u,%u)\n", ahora, NOMBRE[g],
                  ti.x[0], ti.y[0]);
  }
}
// Esquema de montaje (ESP32): GPIO21 SDA, GPIO22 SCL, GPIO4 INT
// y GPIO5 RST del táctil.
