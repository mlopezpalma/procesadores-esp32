// Capítulo 68, proyecto 68c — Caras con ESP-DL en el ESP32-S3.
// Detección en dos etapas (MSR propone candidatos en 120×160 y MNP los
// confirma en 48×48) y reconocimiento con MobileFaceNet (MFN), que
// convierte cada cara en un vector de rasgos. La base de caras se
// guarda en LittleFS. Órdenes por el monitor serie:
//   e  inscribe la cara que tiene delante     b  borra la última
//   x  borra todas                             n  cuántas hay
#include <Arduino.h>
#include <LittleFS.h>
#include "camara.h"
#include "human_face_detect.hpp"
#include "human_face_recognition.hpp"

static HumanFaceDetect* detector = nullptr;
static HumanFaceRecognizer* reconocedor = nullptr;

void setup() {
  Serial.begin(115200);
  delay(1000);
  if (!LittleFS.begin()) {
    Serial.println(
        "LittleFS no monta: ¿subiste los modelos con uploadfs?");
    while (true) delay(1000);
  }
  // RGB565 en QVGA (320×240): el detector reescala a 120×160 por dentro
  if (!iniciarCamara(PIXFORMAT_RGB565, FRAMESIZE_QVGA)) {
    Serial.println("La cámara no arranca");
    while (true) delay(1000);
  }
  detector = new HumanFaceDetect();  // carga perezosa
  reconocedor = new HumanFaceRecognizer("/littlefs/caras.db");
  Serial.printf("PSRAM libre: %u bytes. Órdenes: e, b, x, n\n",
                unsigned(ESP.getFreePsram()));
}

void loop() {
  char orden = Serial.available() ? Serial.read() : 0;
  if (orden == 'x') {
    reconocedor->clear_all_feats();
    Serial.println("Base vacía");
  }
  if (orden == 'b') {
    reconocedor->delete_last_feat();
    Serial.println("Borrada la última");
  }
  if (orden == 'n')
    Serial.printf("%d caras inscritas\n", reconocedor->get_num_feats());

  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) return;
  // esp32-camera entrega RGB565 con el byte alto primero (big endian)
  dl::image::img_t img = {
      .data = fb->buf,
      .width = uint16_t(fb->width),
      .height = uint16_t(fb->height),
      .pix_type = dl::image::DL_IMAGE_PIX_TYPE_RGB565BE};
  uint32_t t0 = millis();
  auto& caras = detector->run(img);
  uint32_t t1 = millis();
  if (!caras.empty()) {
    auto& c = caras.front();
    Serial.printf("cara %.2f en [%d,%d]-[%d,%d]  detección %lu ms",
                  c.score, c.box[0], c.box[1], c.box[2], c.box[3],
                  (unsigned long)(t1 - t0));
    if (orden == 'e') {
      Serial.printf(reconocedor->enroll(img, caras) == ESP_OK
                        ? "  → inscrita (id %d)"
                        : "  → no se pudo inscribir",
                    reconocedor->get_num_feats());
    } else if (reconocedor->get_num_feats() > 0) {
      auto r = reconocedor->recognize(img, caras);
      uint32_t t2 = millis();
      if (r.empty())
        Serial.printf("  desconocida (%lu ms)",
                      (unsigned long)(t2 - t1));
      else
        Serial.printf("  id %d, similitud %.2f (%lu ms)", r[0].id,
                      r[0].similarity, (unsigned long)(t2 - t1));
    }
    Serial.println();
  }
  esp_camera_fb_return(fb);
}
