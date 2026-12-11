// Capítulo 66, proyecto 66a: foto JPEG a la microSD.
// Hace una foto al arrancar y otra cada vez que envías «f» por el
// monitor serie. El número de foto se guarda en NVS para no pisar
// archivos tras un reinicio. Mide la captura y la escritura.
#include <Arduino.h>
#include <Preferences.h>
#include "placa_camara.h"
#include "tarjeta_sd.h"

fs::FS* tarjeta = nullptr;
Preferences prefs;

bool hacerFoto() {
  // El primer fotograma de la cola puede ser antiguo: se descarta.
  camera_fb_t* fb = esp_camera_fb_get();
  if (fb) {
    esp_camera_fb_return(fb);
  }
  int64_t t0 = esp_timer_get_time();
  fb = esp_camera_fb_get();
  int64_t t1 = esp_timer_get_time();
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
  if (tarjeta && Serial.available() && Serial.read() == 'f') {
    hacerFoto();
  }
  delay(20);
}
