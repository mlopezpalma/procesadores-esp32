// Capítulo 16, proyecto a — Tira WS2812 con el RMT, sin biblioteca.
// Cada bit es un símbolo RMT: un nivel alto y uno bajo con duraciones
// en ticks de 125 ns (8 MHz). Pinta un arco iris que avanza y mide
// cuánto tarda en salir cada imagen.
#include <Arduino.h>

// Pin de datos: el LED RGB de la placa o una tira externa
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_DIN = 4;       // ESP32-DevKitC no trae LED RGB
#else
constexpr int PIN_DIN = PIN_RGB_LED;  // S2 18, S3 48, C3/C6/H2 8
#endif
constexpr int NUM_LEDS = 8;       // pon los de tu tira (1 en placa)
constexpr uint32_t F_RMT = 8000000;   // 8 MHz: tick de 125 ns

// Duraciones en ticks (hoja de datos WS2812B, ±150 ns)
constexpr uint16_t T0H = 3;   // 0,375 µs (0,40 ± 0,15)
constexpr uint16_t T0L = 7;   // 0,875 µs (0,85 ± 0,15)
constexpr uint16_t T1H = 6;   // 0,750 µs (0,80 ± 0,15)
constexpr uint16_t T1L = 4;   // 0,500 µs (0,45 ± 0,15)

// 24 símbolos por LED: orden G, R, B y bit más significativo primero
static rmt_data_t simbolos[NUM_LEDS * 24];

static void ponLed(int n, uint8_t r, uint8_t g, uint8_t b) {
  const uint32_t grb = (uint32_t(g) << 16) | (uint32_t(r) << 8) | b;
  rmt_data_t *s = &simbolos[n * 24];
  for (int k = 23; k >= 0; k--, s++) {
    const bool uno = (grb >> k) & 1;
    s->level0 = 1;
    s->duration0 = uno ? T1H : T0H;
    s->level1 = 0;
    s->duration1 = uno ? T1L : T0L;
  }
}

// Rueda de color: 0-255 -> (r, g, b) con brillo bajo (máx. 32)
static void rueda(uint8_t pos, uint8_t &r, uint8_t &g, uint8_t &b) {
  const uint8_t k = pos % 85, sube = k * 32 / 85, baja = 32 - sube;
  if (pos < 85) { r = baja; g = sube; b = 0; }
  else if (pos < 170) { r = 0; g = baja; b = sube; }
  else { r = sube; g = 0; b = baja; }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  // Un canal de transmisión con 1 bloque de memoria y tick de 125 ns
  if (!rmtInit(PIN_DIN, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, F_RMT)) {
    Serial.println("rmtInit falló: ¿pin válido para salida?");
    while (true) delay(1000);
  }
  rmtSetEOT(PIN_DIN, LOW);    // en reposo, la línea queda a 0
  Serial.printf("WS2812 en GPIO%d, %d LED, tick %.0f ns\n", PIN_DIN,
                NUM_LEDS, 1e9 / F_RMT);
}

void loop() {
  static uint8_t fase = 0;
  for (int n = 0; n < NUM_LEDS; n++) {
    uint8_t r, g, b;
    rueda(fase + n * 256 / NUM_LEDS, r, g, b);
    ponLed(n, r, g, b);
  }
  const int64_t t0 = esp_timer_get_time();
  rmtWrite(PIN_DIN, simbolos, RMT_SYMBOLS_OF(simbolos),
           RMT_WAIT_FOR_EVER);
  const int64_t t1 = esp_timer_get_time();
  if (fase == 0) {
    Serial.printf("Imagen de %d bits en %lld us\n", NUM_LEDS * 24,
                  t1 - t0);
  }
  fase++;
  delay(20);  // > 50 µs a 0: los LED copian el dato a la salida
}
