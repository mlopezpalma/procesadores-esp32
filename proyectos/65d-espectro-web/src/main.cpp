// Capítulo 65, proyecto 65d — Analizador de espectro en el navegador:
// el núcleo 1 calcula la FFT de 1024 puntos (ESP-DSP) del INMP441 y
// las 32 bandas logarítmicas con prioridad alta; loop(), con
// prioridad 1, encola cada 50 ms un mensaje WebSocket binario de 32
// bytes para todos los navegadores (capítulo «HTTP y la web en el
// ESP32»), y la pila WiFi lo envía desde el núcleo 0.
#include <Arduino.h>
#include <AsyncTCP.h>
#include <ESPAsyncWebServer.h>
#include <WiFi.h>
#include "esp_dsp.h"
#include "pagina.h"
#include "pines.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t FS = 48000;
constexpr int N = 1024, BANDAS = 32;
audio::Cadena cadena;
AsyncWebServer servidor(80);
AsyncWebSocket ws("/ws");
alignas(16) float x[N], ventana[N], datos[2 * N];
int borde[BANDAS + 1];
uint8_t mensaje[BANDAS];                // dBFS + 100, de 0 a 100
portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;

void tareaAudio(void*) {
  uint8_t local[BANDAS];
  while (true) {
    cadena.lee(x, N);
    for (int i = 0; i < N; i++) {
      datos[2 * i] = x[i] * ventana[i];
      datos[2 * i + 1] = 0;
    }
    dsps_fft2r_fc32(datos, N);
    dsps_bit_rev_fc32(datos, N);
    for (int b = 0; b < BANDAS; b++) {
      float e = 0;
      for (int k = borde[b]; k < borde[b + 1]; k++)
        e += datos[2 * k] * datos[2 * k] +
             datos[2 * k + 1] * datos[2 * k + 1];
      const float db = 10.0f * log10f(e * 16.0f / (N * N) + 1e-12f);
      local[b] = (uint8_t)constrain(db + 100.0f, 0.0f, 100.0f);
    }
    portENTER_CRITICAL(&cerrojo);       // copia corta y atómica
    memcpy(mensaje, local, BANDAS);
    portEXIT_CRITICAL(&cerrojo);
  }
}

void setup() {
  Serial.begin(115200);
  dsps_fft2r_init_fc32(NULL, CONFIG_DSP_MAX_FFT_SIZE);
  dsps_wind_hann_f32(ventana, N);
  for (int b = 0; b <= BANDAS; b++) {
    const float f = 50.0f * powf(400.0f, (float)b / BANDAS);
    borde[b] = max(1, (int)lroundf(f * N / FS));
    if (b > 0 && borde[b] <= borde[b - 1]) borde[b] = borde[b - 1] + 1;
  }
  if (!cadena.inicia(PINES, FS, 4, 256)) Serial.println("Sin I2S");
  xTaskCreatePinnedToCore(tareaAudio, "audio", 8192, nullptr,
                          configMAX_PRIORITIES - 2, nullptr, 1);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  servidor.addHandler(&ws);
  servidor.on("/", HTTP_GET, [](AsyncWebServerRequest* r) {
    r->send(200, "text/html", PAGINA);
  });
}

void loop() {                           // núcleo 1, prioridad baja
  static bool arrancado = false;
  static uint32_t t = 0;
  if (!arrancado && WiFi.status() == WL_CONNECTED) {
    arrancado = true;
    servidor.begin();
    Serial.printf("Abre http://%s/\n",
                  WiFi.localIP().toString().c_str());
  }
  if (arrancado && millis() - t >= 50) {
    t = millis();
    uint8_t copia[BANDAS];
    portENTER_CRITICAL(&cerrojo);
    memcpy(copia, mensaje, BANDAS);
    portEXIT_CRITICAL(&cerrojo);
    ws.binaryAll(copia, BANDAS);        // encola; AsyncTCP lo envía
    ws.cleanupClients();
  }
  delay(5);
}
