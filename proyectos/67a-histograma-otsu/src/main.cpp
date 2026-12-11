// Capítulo 67, proyecto 67a: histograma y umbral de Otsu en la placa.
// Cada fotograma QVGA en grises: histograma, umbral de Otsu y
// binarización. Cada segundo imprime el umbral, la fracción de píxeles
// claros y el tiempo de cada paso; con «h», el histograma en 32 barras.
#include <Arduino.h>
#include "placa_camara.h"
#include "vision.h"

uint8_t* binaria = nullptr;           // imagen binarizada, en PSRAM
uint32_t hist[256];

void dibujarHistograma(int t) {
  uint32_t barras[32] = {0}, maximo = 1;
  for (int k = 0; k < 256; k++) {
    barras[k / 8] += hist[k];
  }
  for (uint32_t b : barras) {
    maximo = max(maximo, b);
  }
  for (int i = 0; i < 32; i++) {      // una barra por cada 8 niveles
    Serial.printf("%3d-%3d %c ", 8 * i, 8 * i + 7,
                  (t >= 8 * i && t < 8 * i + 8) ? '<' : ' ');
    for (uint32_t j = 0; j < 50 * barras[i] / maximo; j++) {
      Serial.print('#');
    }
    Serial.println();
  }
}

void setup() {
  Serial.begin(115200);
  if (iniciarCamara(PIXFORMAT_GRAYSCALE, FRAMESIZE_QVGA, 2) != ESP_OK) {
    return;
  }
  binaria = (uint8_t*)ps_malloc(320 * 240);
}

void loop() {
  static uint32_t informe = 0;
  camera_fb_t* fb = binaria ? esp_camera_fb_get() : nullptr;
  if (!fb) {
    delay(100);
    return;
  }
  int n = fb->width * fb->height;
  int64_t t0 = esp_timer_get_time();
  vision::histograma(fb->buf, n, hist);
  int64_t t1 = esp_timer_get_time();
  int t = vision::umbralOtsu(hist);
  int64_t t2 = esp_timer_get_time();
  vision::umbralizar(fb->buf, binaria, n, t);
  int64_t t3 = esp_timer_get_time();
  esp_camera_fb_return(fb);
  uint32_t claros = 0;
  for (int k = t + 1; k < 256; k++) {
    claros += hist[k];
  }
  if (millis() - informe > 1000) {
    informe = millis();
    Serial.printf("Otsu t=%d, claros %.1f %% | histograma %lld us, "
                  "Otsu %lld us, umbral %lld us\n", t,
                  100.0f * claros / n,
                  t1 - t0, t2 - t1, t3 - t2);
  }
  if (Serial.available() && Serial.read() == 'h') {
    dibujarHistograma(t);
  }
}
