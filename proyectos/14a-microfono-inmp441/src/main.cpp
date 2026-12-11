// 14a: micrófono INMP441 por I2S (formato Philips, 24 bits en
// ranuras de 32). Cada bloque de 512 muestras imprime el nivel en
// dBFS, una estimación del nivel sonoro en dB SPL y la frecuencia
// con más energía según una FFT con ventana de Hann.
#include <Arduino.h>
#include <ESP_I2S.h>
#include "fft.h"
#include "pines_i2s.h"

constexpr uint32_t FS = 16000;    // muestras por segundo
constexpr size_t N = 512;         // muestras por bloque (potencia de 2)
constexpr float FONDO = 8388608;  // 2^23: fondo de escala con 24 bits
// Hoja de datos del INMP441: -26 dBFS con 94 dB SPL a 1 kHz
constexpr float SENSIBILIDAD_DBFS = -26.0f;
constexpr float REFERENCIA_SPL = 94.0f;

I2SClass i2s;
int32_t crudo[N];
float re[N], im[N];

void setup() {
  Serial.begin(115200);
  delay(500);
  i2s.setPins(PIN_BCLK, PIN_WS, -1, PIN_DIN);  // sin salida de datos
  // L/R del micrófono a GND: canal izquierdo; 32 relojes por ranura
  if (!i2s.begin(I2S_MODE_STD, FS, I2S_DATA_BIT_WIDTH_32BIT,
                 I2S_SLOT_MODE_MONO, I2S_STD_SLOT_LEFT)) {
    Serial.println("No arranca el I2S");
    while (true) delay(1000);
  }
  Serial.printf("INMP441: BCLK=%d WS=%d SD=%d, %lu Hz\n", PIN_BCLK,
                PIN_WS, PIN_DIN, (unsigned long)FS);
}

void loop() {
  size_t leidos = i2s.readBytes((char*)crudo, sizeof(crudo));
  if (leidos != sizeof(crudo)) return;
  // 1) de 32 a 24 bits con signo y quitar la continua
  double media = 0;
  for (size_t k = 0; k < N; k++) {
    re[k] = (float)(crudo[k] >> 8);
    media += re[k];
  }
  media /= N;
  double suma2 = 0;
  for (size_t k = 0; k < N; k++) {
    re[k] -= (float)media;
    suma2 += (double)re[k] * re[k];
  }
  // 2) nivel: un seno de amplitud FONDO daría 0 dBFS
  float rms = sqrt(suma2 / N);
  float dbfs = 20.0f * log10f(rms * sqrtf(2.0f) / FONDO + 1e-12f);
  float spl = dbfs - SENSIBILIDAD_DBFS + REFERENCIA_SPL;
  // 3) espectro con ventana de Hann
  for (size_t k = 0; k < N; k++) {
    re[k] *= 0.5f - 0.5f * cosf(2.0f * (float)M_PI * k / (N - 1));
    im[k] = 0;
  }
  fft(re, im, N);
  size_t pico = 1;
  float maximo = 0;
  for (size_t k = 1; k < N / 2; k++) {  // sin la componente continua
    float m = re[k] * re[k] + im[k] * im[k];
    if (m > maximo) { maximo = m; pico = k; }
  }
  float fPico = (float)pico * FS / N;  // resolución FS/N = 31,25 Hz
  Serial.printf("%6.1f dBFS  ~%5.1f dB SPL  pico %6.0f Hz\n", dbfs, spl,
                fPico);
}
