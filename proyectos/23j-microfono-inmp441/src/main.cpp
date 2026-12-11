// Capítulo 23, proyecto j — Micrófono I2S INMP441: nivel sonoro.
// El INMP441 entrega muestras de 24 bits justificadas a la
// izquierda en ranuras de 32 bits (canal izquierdo con L/R a GND).
// El programa lee 1024 muestras a 16 kHz (64 ms), quita la continua,
// calcula el valor eficaz (RMS) y lo da en dBFS y en dB SPL con la
// sensibilidad de la hoja de datos: −26 dBFS a 94 dB SPL. El bus
// I2S se explica en el capítulo 14.
#include <Arduino.h>
#include <ESP_I2S.h>
#include <math.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_BCLK = 32, PIN_WS = 25, PIN_SD = 33;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_BCLK = 12, PIN_WS = 13, PIN_SD = 14;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_BCLK = 4, PIN_WS = 5, PIN_SD = 6;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_BCLK = 21, PIN_WS = 22, PIN_SD = 23;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_BCLK = 10, PIN_WS = 11, PIN_SD = 12;
#endif
constexpr uint32_t FS = 16000;         // muestras por segundo
constexpr size_t N = 1024;             // 64 ms por bloque
constexpr float FONDO_ESCALA = 8388607.0f;    // 2²³ − 1
constexpr float DB_SPL_EN_0_DBFS = 120.0f;    // 94 − (−26)

I2SClass i2s;
int32_t bloque[N];

void setup() {
  Serial.begin(115200);
  delay(1500);
  i2s.setPins(PIN_BCLK, PIN_WS, -1, PIN_SD);   // sin salida (DOUT)
  if (!i2s.begin(I2S_MODE_STD, FS, I2S_DATA_BIT_WIDTH_32BIT,
                 I2S_SLOT_MODE_MONO, I2S_STD_SLOT_LEFT)) {
    Serial.println("No se pudo iniciar el I2S");
    while (true) delay(1000);
  }
}

void loop() {
  size_t leidos = i2s.readBytes((char *)bloque, sizeof bloque) / 4;
  if (leidos == 0) return;
  double suma = 0, suma2 = 0;
  for (size_t k = 0; k < leidos; k++) {
    int32_t m = bloque[k] >> 8;        // 24 bits con signo
    suma += m;
    suma2 += (double)m * m;
  }
  double media = suma / leidos;
  double rms = sqrt(suma2 / leidos - media * media);
  // dBFS referidos a un seno de fondo de escala (pico = 2²³ − 1)
  double dbfs = 20 * log10(rms * sqrt(2.0) / FONDO_ESCALA + 1e-12);
  Serial.printf("RMS %.0f  %.1f dBFS  ≈ %.1f dB SPL  (continua %.0f)\n",
                rms, dbfs, dbfs + DB_SPL_EN_0_DBFS, media);
}
