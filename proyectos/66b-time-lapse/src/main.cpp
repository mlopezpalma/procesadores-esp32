// Capítulo 66, proyecto 66b: time-lapse en la microSD.
// Despierta, hace una foto, la guarda en /lapso y vuelve a dormir
// INTERVALO_S segundos. Entre fotos el sensor queda apagado (PWDN)
// en la ESP32-CAM. El número de foto vive en NVS.
#include <Arduino.h>
#include <Preferences.h>
#include "driver/gpio.h"
#include "placa_camara.h"
#include "tarjeta_sd.h"

constexpr uint32_t INTERVALO_S = 60;   // una foto por minuto
constexpr int DESCARTES = 4;           // fotogramas para la exposición

void dormir() {
  esp_camera_deinit();
  if (CAM_PWDN >= 0) {                 // apaga el sensor y lo mantiene
    pinMode(CAM_PWDN, OUTPUT);
    digitalWrite(CAM_PWDN, HIGH);
    gpio_hold_en((gpio_num_t)CAM_PWDN);
    gpio_deep_sleep_hold_en();
  }
  Serial.printf("A dormir %lu s\n", (unsigned long)INTERVALO_S);
  Serial.flush();
  esp_sleep_enable_timer_wakeup(INTERVALO_S * 1000000ULL);
  esp_deep_sleep_start();
}

void setup() {
  int64_t t0 = esp_timer_get_time();
  Serial.begin(115200);
  if (CAM_PWDN >= 0) {
    gpio_hold_dis((gpio_num_t)CAM_PWDN);   // suelta el pin retenido
  }
  if (iniciarCamara(PIXFORMAT_JPEG, FRAMESIZE_VGA, 1, 12) != ESP_OK) {
    dormir();
  }
  fs::FS* tarjeta = montarSD();
  if (!tarjeta) {
    Serial.println("Sin microSD");
    dormir();
  }
  tarjeta->mkdir("/lapso");
  // Con un solo búfer cada fb_get espera un fotograma nuevo: los
  // primeros salen oscuros mientras el AEC ajusta la exposición.
  for (int i = 0; i < DESCARTES; i++) {
    camera_fb_t* viejo = esp_camera_fb_get();
    if (viejo) {
      esp_camera_fb_return(viejo);
    }
  }
  camera_fb_t* fb = esp_camera_fb_get();
  if (fb) {
    Preferences prefs;
    prefs.begin("lapso", false);
    uint32_t n = prefs.getUInt("n", 0);
    char ruta[28];
    snprintf(ruta, sizeof ruta, "/lapso/%05lu.jpg", (unsigned long)n);
    File f = tarjeta->open(ruta, FILE_WRITE);
    if (f && f.write(fb->buf, fb->len) == fb->len) {
      prefs.putUInt("n", n + 1);
    }
    f.close();
    prefs.end();
    Serial.printf("%s: %u bytes\n", ruta, fb->len);
    esp_camera_fb_return(fb);
  }
  int64_t despierto = (esp_timer_get_time() - t0) / 1000;
  Serial.printf("Despierto %lld ms\n", despierto);
  dormir();
}

void loop() {}
