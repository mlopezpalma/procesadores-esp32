// Capítulo 66, ejercicio 6: el proyecto 66a con flash a petición.
// «f» hace una foto; «l» hace que la siguiente lleve el LED de flash
// (GPIO4 en la ESP32-CAM), que se apaga en cuanto llega el fotograma.
// Las placas sin flash (LED_FLASH = -1) ignoran «l».
#include <Arduino.h>
#include <Preferences.h>
#include "placa_camara.h"
#include "tarjeta_sd.h"

fs::FS* tarjeta = nullptr;
Preferences prefs;
bool conFlash = false;                // lo pide «l» para la siguiente

bool hacerFoto() {
  // El primer fotograma de la cola puede ser antiguo: se descarta.
  camera_fb_t* fb = esp_camera_fb_get();
  if (fb) {
    esp_camera_fb_return(fb);
  }
  bool flash = conFlash && LED_FLASH >= 0;
  if (flash) {
    digitalWrite(LED_FLASH, HIGH);
    // El AEC ajusta la exposición a la luz nueva: dos fotogramas.
    for (int i = 0; i < 2; i++) {
      camera_fb_t* viejo = esp_camera_fb_get();
      if (viejo) {
        esp_camera_fb_return(viejo);
      }
    }
  }
  int64_t t0 = esp_timer_get_time();
  fb = esp_camera_fb_get();
  int64_t t1 = esp_timer_get_time();
  if (flash) {
    digitalWrite(LED_FLASH, LOW);     // apagado nada más capturar
  }
  conFlash = false;
  if (!fb) {
    Serial.println("Sin fotograma");
    return false;
  }
  uint32_t n = prefs.getUInt("n", 0) + 1;
  char ruta[24];
  snprintf(ruta, sizeof ruta, "/foto_%04lu.jpg", (unsigned long)n);
  File f = tarjeta->open(ruta, FILE_WRITE);
  size_t escritos = f ? f.write(fb->buf, fb->len) : 0;
  f.close();
  int64_t t2 = esp_timer_get_time();
  Serial.printf("%s: %ux%u, %u bytes; captura %lld ms, SD %lld ms\n",
                ruta, fb->width, fb->height, fb->len,
                (t1 - t0) / 1000, (t2 - t1) / 1000);
  bool ok = escritos == fb->len;
  esp_camera_fb_return(fb);
  if (ok) {
    prefs.putUInt("n", n);
  }
  return ok;
}

void setup() {
  Serial.begin(115200);
  delay(1500);                     // tiempo para abrir el monitor
  prefs.begin("camara", false);
  if (LED_FLASH >= 0) {
    pinMode(LED_FLASH, OUTPUT);
    digitalWrite(LED_FLASH, LOW);
  }
  // SVGA (800 x 600) en JPEG de calidad 10 con dos búferes.
  if (iniciarCamara(PIXFORMAT_JPEG, FRAMESIZE_SVGA, 2, 10) != ESP_OK) {
    return;
  }
  tarjeta = montarSD();
  if (!tarjeta) {
    Serial.println("No hay tarjeta microSD (FAT32)");
    return;
  }
  delay(500);                      // deja que se ajuste la exposición
  hacerFoto();
  Serial.println("Envía «f» para otra foto");
}

void loop() {
  if (tarjeta && Serial.available()) {
    char c = Serial.read();
    if (c == 'l') {
      conFlash = true;
      Serial.println("La siguiente foto, con flash");
    } else if (c == 'f') {
      hacerFoto();
    }
  }
  delay(20);
}
