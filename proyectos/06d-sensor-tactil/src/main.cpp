// Capítulo 6 — Sensor táctil capacitivo (ESP32, ESP32-S2 y ESP32-S3).
// Al arrancar mide la línea base sin tocar. Después compara cada
// lectura con un umbral relativo y con histéresis, y avisa al tocar.
// En el ESP32 la lectura BAJA al tocar; en el S2 y el S3, SUBE.
#include <Arduino.h>

constexpr uint8_t PIN_TACTIL = 4;   // ESP32: T0; S2 y S3: T4
constexpr int MUESTRAS_BASE = 32;   // lecturas para la línea base
constexpr float UMBRAL = 0.05f;     // cambio relativo para «tocado»
constexpr float HISTERESIS = 0.02f; // para «suelto» basta con menos

#if SOC_TOUCH_SENSOR_VERSION == 1
constexpr int SIGNO = -1;  // ESP32: tocar reduce la lectura
#else
constexpr int SIGNO = +1;  // S2 y S3: tocar aumenta la lectura
#endif

float base = 0;
bool tocado = false;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("No toques el electrodo: midiendo la línea base...");
  uint64_t suma = 0;
  for (int i = 0; i < MUESTRAS_BASE; i++) {
    suma += touchRead(PIN_TACTIL);
    delay(20);
  }
  base = suma / (float)MUESTRAS_BASE;
  Serial.printf("Línea base: %.0f\n", base);
}

void loop() {
  const float lectura = touchRead(PIN_TACTIL);
  const float cambio = SIGNO * (lectura - base) / base;  // relativo
  if (!tocado && cambio > UMBRAL) {
    tocado = true;
    Serial.printf("TOCADO  (lectura %.0f, cambio %+.1f %%)\n",
                  lectura, 100 * cambio);
  } else if (tocado && cambio < UMBRAL - HISTERESIS) {
    tocado = false;
    Serial.printf("suelto  (lectura %.0f)\n", lectura);
  }
  delay(50);
}
