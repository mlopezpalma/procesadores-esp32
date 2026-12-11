// Capítulo 22, proyecto 22c — Radar Doppler RCWL-0516. El módulo
// mezcla su emisión con el eco, filtra la frecuencia de batido
// (Doppler) y, si supera un umbral, pone OUT a 3,3 V unos segundos.
// El ESP32 solo ve esa salida: anota cada activación y su duración.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_OUT = 27;   // OUT del RCWL-0516
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_OUT = 2;    // el 4 es pin de arranque en el C6
#else
constexpr int PIN_OUT = 4;
#endif

volatile uint32_t tCambio = 0;
volatile bool cambio = false;

static void IRAM_ATTR alCambiar() {
  tCambio = millis();
  cambio = true;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_OUT, INPUT);
  attachInterrupt(PIN_OUT, alCambiar, CHANGE);
  Serial.println("RCWL-0516: espera unos segundos a que se estabilice");
}

void loop() {
  static uint32_t inicio = 0, activaciones = 0;
  if (!cambio) return;
  cambio = false;
  bool activo = digitalRead(PIN_OUT);
  if (activo) {
    inicio = tCambio;
    activaciones++;
    Serial.printf("%lu ms: MOVIMIENTO (activación %lu)\n",
                  (unsigned long)tCambio, (unsigned long)activaciones);
  } else {
    Serial.printf("%lu ms: reposo; OUT estuvo alta %lu ms\n",
                  (unsigned long)tCambio,
                  (unsigned long)(tCambio - inicio));
  }
}
