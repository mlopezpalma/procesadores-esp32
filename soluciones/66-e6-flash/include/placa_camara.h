// Pines de la cámara en las tres placas del capítulo 66 y una
// función que arranca el controlador esp32-camera del núcleo 3.3.13.
// Pines: camera_pins.h del ejemplo CameraWebServer del núcleo.
#pragma once
#include <Arduino.h>
#include "esp_camera.h"

#if CONFIG_IDF_TARGET_ESP32
// ESP32-CAM de AI-Thinker (modelo CAMERA_MODEL_AI_THINKER)
constexpr char NOMBRE_PLACA[] = "ESP32-CAM (AI-Thinker)";
constexpr int CAM_PWDN = 32;   // alto = sensor apagado
constexpr int CAM_RESET = -1;  // sin pin: reset por SCCB
constexpr int CAM_XCLK = 0;    // también es pin de arranque
constexpr int CAM_SIOD = 26, CAM_SIOC = 27;           // SCCB
constexpr int CAM_D[8] = {5, 18, 19, 21, 36, 39, 34, 35};  // D0..D7
constexpr int CAM_VSYNC = 25, CAM_HREF = 23, CAM_PCLK = 22;
constexpr int LED_FLASH = 4;   // LED blanco del flash
#elif CONFIG_IDF_TARGET_ESP32S3 && defined(PLACA_S3_EYE)
// ESP32-S3-EYE de Espressif (CAMERA_MODEL_ESP32S3_EYE)
constexpr char NOMBRE_PLACA[] = "ESP32-S3-EYE";
constexpr int CAM_PWDN = -1, CAM_RESET = -1;
constexpr int CAM_XCLK = 15;
constexpr int CAM_SIOD = 4, CAM_SIOC = 5;
constexpr int CAM_D[8] = {11, 9, 8, 10, 12, 18, 17, 16};
constexpr int CAM_VSYNC = 6, CAM_HREF = 7, CAM_PCLK = 13;
constexpr int LED_FLASH = -1;  // no tiene flash
#elif CONFIG_IDF_TARGET_ESP32S3
// XIAO ESP32S3 Sense de Seeed (CAMERA_MODEL_XIAO_ESP32S3)
constexpr char NOMBRE_PLACA[] = "XIAO ESP32S3 Sense";
constexpr int CAM_PWDN = -1, CAM_RESET = -1;
constexpr int CAM_XCLK = 10;
constexpr int CAM_SIOD = 40, CAM_SIOC = 39;
constexpr int CAM_D[8] = {15, 17, 18, 16, 14, 12, 11, 48};
constexpr int CAM_VSYNC = 38, CAM_HREF = 47, CAM_PCLK = 13;
constexpr int LED_FLASH = -1;
#else
#error "esp32-camera solo existe para ESP32, ESP32-S2 y ESP32-S3"
#endif

// Arranca la cámara. nbuf = búferes de fotograma (en PSRAM si la hay).
inline esp_err_t iniciarCamara(pixformat_t formato, framesize_t tam,
                               int nbuf = 2, int calidadJpeg = 12) {
  camera_config_t c = {};
  c.pin_pwdn = CAM_PWDN;
  c.pin_reset = CAM_RESET;
  c.pin_xclk = CAM_XCLK;
  c.pin_sccb_sda = CAM_SIOD;
  c.pin_sccb_scl = CAM_SIOC;
  c.pin_d0 = CAM_D[0]; c.pin_d1 = CAM_D[1];
  c.pin_d2 = CAM_D[2]; c.pin_d3 = CAM_D[3];
  c.pin_d4 = CAM_D[4]; c.pin_d5 = CAM_D[5];
  c.pin_d6 = CAM_D[6]; c.pin_d7 = CAM_D[7];
  c.pin_vsync = CAM_VSYNC;
  c.pin_href = CAM_HREF;
  c.pin_pclk = CAM_PCLK;
  c.xclk_freq_hz = 20000000;          // 20 MHz, como el ejemplo oficial
  c.ledc_timer = LEDC_TIMER_0;        // XCLK por LEDC (solo en ESP32)
  c.ledc_channel = LEDC_CHANNEL_0;
  c.pixel_format = formato;
  c.frame_size = tam;
  c.jpeg_quality = calidadJpeg;       // 0-63: menos es más calidad
  c.fb_count = nbuf;
  c.fb_location = psramFound() ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  c.grab_mode = nbuf > 1 ? CAMERA_GRAB_LATEST : CAMERA_GRAB_WHEN_EMPTY;
  esp_err_t e = esp_camera_init(&c);
  if (e != ESP_OK) {
    Serial.printf("Cámara: error 0x%x en %s\n", e, NOMBRE_PLACA);
    return e;
  }
  sensor_t* s = esp_camera_sensor_get();
  Serial.printf("Cámara: sensor PID 0x%x en %s, PSRAM %u KB\n",
                s->id.PID, NOMBRE_PLACA, ESP.getPsramSize() / 1024);
  if (s->id.PID == OV3660_PID) {      // el OV3660 sale volteado
    s->set_vflip(s, 1);
  }
  return ESP_OK;
}
