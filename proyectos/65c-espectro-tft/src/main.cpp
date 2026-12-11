// Capítulo 65, proyecto 65c — Analizador de espectro en una TFT: el
// núcleo 1 lee 1024 muestras del INMP441 a 48 kHz, aplica la ventana
// de Hann y la FFT de ESP-DSP y agrupa los cajones en 32 bandas de
// anchura logarítmica (50 Hz a 20 kHz); el núcleo 0 dibuja las barras
// en un sprite y lo envía por SPI con DMA. Resolución: 46,9 Hz.
#include <Arduino.h>
#include "esp_dsp.h"
#include "pantalla.h"

constexpr uint32_t FS = 48000;
constexpr int N = 1024, BANDAS = 32;
constexpr float FMIN = 50, FMAX = 20000;
audio::Cadena cadena;
LGFX tft;
LGFX_Sprite lienzo(&tft);
alignas(16) float x[N], ventana[N], datos[2 * N];
float bandas[BANDAS];                   // dBFS de cada banda
int borde[BANDAS + 1];                  // cajón donde empieza cada una
SemaphoreHandle_t cerrojo;

void tareaAudio(void*) {
  float local[BANDAS];
  while (true) {
    cadena.lee(x, N);
    for (int i = 0; i < N; i++) {
      datos[2 * i] = x[i] * ventana[i];
      datos[2 * i + 1] = 0;
    }
    dsps_fft2r_fc32(datos, N);
    dsps_bit_rev_fc32(datos, N);
    // Hann: un seno de amplitud 1 da |X| = N/4 -> 0 dBFS
    const float escala = 4.0f / N;
    for (int b = 0; b < BANDAS; b++) {
      float e = 0;
      for (int k = borde[b]; k < borde[b + 1]; k++) {
        const float re = datos[2 * k] * escala;
        const float im = datos[2 * k + 1] * escala;
        e += re * re + im * im;
      }
      local[b] = 10.0f * log10f(e + 1e-12f);
    }
    xSemaphoreTake(cerrojo, portMAX_DELAY);
    memcpy(bandas, local, sizeof(bandas));
    xSemaphoreGive(cerrojo);
  }
}

void tareaDibujo(void*) {               // núcleo 0
  static float pico[BANDAS];
  const int ancho = 320 / BANDAS;
  float b[BANDAS];
  while (true) {
    xSemaphoreTake(cerrojo, portMAX_DELAY);
    memcpy(b, bandas, sizeof(b));
    xSemaphoreGive(cerrojo);
    lienzo.fillScreen(TFT_BLACK);
    for (int k = 0; k < BANDAS; k++) {  // de -90 a 0 dBFS
      const int h = constrain((int)((b[k] + 90) * 200 / 90), 0, 200);
      pico[k] = max(pico[k] - 2.0f, (float)h);   // pico que cae
      lienzo.fillRect(k * ancho + 1, 200 - h, ancho - 2, h, TFT_GREEN);
      lienzo.drawFastHLine(k * ancho + 1, 200 - (int)pico[k],
                           ancho - 2, TFT_WHITE);
    }
    lienzo.pushSprite(0, 20);
    vTaskDelay(pdMS_TO_TICKS(20));      // unas 40 imágenes/s
  }
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_BL, 5000, 8);
  ledcWrite(PIN_BL, 255);
  tft.init();
  tft.setRotation(1);                   // apaisada: 320 x 240
  lienzo.setColorDepth(8);
  lienzo.createSprite(320, 200);
  dsps_fft2r_init_fc32(NULL, CONFIG_DSP_MAX_FFT_SIZE);
  dsps_wind_hann_f32(ventana, N);
  for (int b = 0; b <= BANDAS; b++) {   // bordes logarítmicos
    const float f = FMIN * powf(FMAX / FMIN, (float)b / BANDAS);
    borde[b] = max(1, (int)lroundf(f * N / FS));
    if (b > 0 && borde[b] <= borde[b - 1]) borde[b] = borde[b - 1] + 1;
  }
  cerrojo = xSemaphoreCreateMutex();
  if (!cadena.inicia(PINES, FS, 4, 256)) Serial.println("Sin I2S");
  xTaskCreatePinnedToCore(tareaAudio, "audio", 8192, nullptr,
                          configMAX_PRIORITIES - 2, nullptr, 1);
  xTaskCreatePinnedToCore(tareaDibujo, "dibujo", 4096, nullptr, 1,
                          nullptr, 0);
}

void loop() { vTaskDelay(portMAX_DELAY); }

