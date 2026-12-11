// camara.h — pines e inicio de la cámara de las placas del cap. 66.
// Pines copiados de camera_pins.h del ejemplo CameraWebServer del
// núcleo 3.3.13 (libraries/ESP32/examples/Camera/CameraWebServer):
//   entorno esp32   → ESP32-CAM de AI-Thinker (OV2640, PSRAM de 4 MB);
//   entorno esp32s3 → ESP32-S3-EYE, o XIAO ESP32S3 Sense si se compila
//                     con -DCAMARA_XIAO.
#pragma once
#include <Arduino.h>
#include "esp_camera.h"

#if CONFIG_IDF_TARGET_ESP32  // ESP32-CAM (AI-Thinker)
constexpr int CAM_PWDN = 32, CAM_RESET = -1, CAM_XCLK = 0;
constexpr int CAM_SIOD = 26, CAM_SIOC = 27;
constexpr int CAM_D[8] = {5, 18, 19, 21, 36, 39, 34, 35};  // Y2…Y9
constexpr int CAM_VSYNC = 25, CAM_HREF = 23, CAM_PCLK = 22;
#elif defined(CAMARA_XIAO)  // XIAO ESP32S3 Sense
constexpr int CAM_PWDN = -1, CAM_RESET = -1, CAM_XCLK = 10;
constexpr int CAM_SIOD = 40, CAM_SIOC = 39;
constexpr int CAM_D[8] = {15, 17, 18, 16, 14, 12, 11, 48};
constexpr int CAM_VSYNC = 38, CAM_HREF = 47, CAM_PCLK = 13;
#else                       // ESP32-S3-EYE
constexpr int CAM_PWDN = -1, CAM_RESET = -1, CAM_XCLK = 15;
constexpr int CAM_SIOD = 4, CAM_SIOC = 5;
constexpr int CAM_D[8] = {11, 9, 8, 10, 12, 18, 17, 16};
constexpr int CAM_VSYNC = 6, CAM_HREF = 7, CAM_PCLK = 13;
#endif

// Arranca la cámara con el formato y la resolución pedidos; el búfer
// va en PSRAM y siempre se entrega la imagen más reciente.
inline bool iniciarCamara(pixformat_t formato, framesize_t tam,
                          int calidad_jpeg = 12) {
  camera_config_t c = {};
  c.pin_pwdn = CAM_PWDN;
  c.pin_reset = CAM_RESET;
  c.pin_xclk = CAM_XCLK;
  c.pin_sccb_sda = CAM_SIOD;
  c.pin_sccb_scl = CAM_SIOC;
  c.pin_d0 = CAM_D[0];
  c.pin_d1 = CAM_D[1];
  c.pin_d2 = CAM_D[2];
  c.pin_d3 = CAM_D[3];
  c.pin_d4 = CAM_D[4];
  c.pin_d5 = CAM_D[5];
  c.pin_d6 = CAM_D[6];
  c.pin_d7 = CAM_D[7];
  c.pin_vsync = CAM_VSYNC;
  c.pin_href = CAM_HREF;
  c.pin_pclk = CAM_PCLK;
  c.xclk_freq_hz = 20000000;
  c.ledc_timer = LEDC_TIMER_0;
  c.ledc_channel = LEDC_CHANNEL_0;
  c.pixel_format = formato;
  c.frame_size = tam;
  c.jpeg_quality = calidad_jpeg;
  c.fb_count = 2;
  c.fb_location = psramFound() ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  return esp_camera_init(&c) == ESP_OK;
}
