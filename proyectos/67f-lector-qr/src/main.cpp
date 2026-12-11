// Capítulo 67, proyecto 67f: lector de códigos QR con quirc.
// La cámara da escala de grises QVGA; quirc busca los tres patrones
// de posición, corrige la perspectiva y decodifica (Reed-Solomon).
// Imprime cada código nuevo y el tiempo de cada fase.
#include <Arduino.h>
#include "placa_camara.h"
extern "C" {
#include "quirc.h"
}

quirc* lector = nullptr;
// Fuera de la pila: quirc_data ocupa unos 9 KB y la tarea de loop()
// tiene 8 KB de pila.
quirc_code codigo;
quirc_data datos;
char ultimo[256] = "";
uint32_t ultimoMs = 0;

void setup() {
  Serial.begin(115200);
  if (iniciarCamara(PIXFORMAT_GRAYSCALE, FRAMESIZE_QVGA, 2) != ESP_OK) {
    return;
  }
  lector = quirc_new();
  // quirc reserva imagen y etiquetas: 2 x 76 800 bytes (va a PSRAM).
  if (!lector || quirc_resize(lector, 320, 240) < 0) {
    Serial.println("quirc: sin memoria");
    lector = nullptr;
    return;
  }
  Serial.printf("quirc %s listo\n", quirc_version());
}

void loop() {
  if (!lector) {
    delay(1000);
    return;
  }
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    return;
  }
  int64_t t0 = esp_timer_get_time();
  int w, h;
  uint8_t* imagen = quirc_begin(lector, &w, &h);
  memcpy(imagen, fb->buf, size_t(w) * h);
  esp_camera_fb_return(fb);
  quirc_end(lector);                    // localizar: umbral y regiones
  int64_t t1 = esp_timer_get_time();
  int n = quirc_count(lector);
  for (int i = 0; i < n; i++) {
    quirc_extract(lector, i, &codigo);  // muestrea la rejilla
    quirc_decode_error_t e = quirc_decode(&codigo, &datos);
    if (e == QUIRC_ERROR_DATA_ECC) {    // ¿visto en un espejo?
      quirc_flip(&codigo);
      e = quirc_decode(&codigo, &datos);
    }
    if (e != QUIRC_SUCCESS) {
      Serial.printf("QR ilegible: %s\n", quirc_strerror(e));
      continue;
    }
    const char* texto = (const char*)datos.payload;
    if (strcmp(texto, ultimo) != 0 || millis() - ultimoMs > 3000) {
      strncpy(ultimo, texto, sizeof ultimo - 1);
      Serial.printf("QR v%d: %s\n", datos.version, texto);
    }
    ultimoMs = millis();
  }
  int64_t t2 = esp_timer_get_time();
  static uint32_t informe = 0;
  if (millis() - informe > 5000) {
    informe = millis();
    Serial.printf("localizar %lld ms, decodificar %lld ms, %d QR\n",
                  (t1 - t0) / 1000, (t2 - t1) / 1000, n);
  }
}
