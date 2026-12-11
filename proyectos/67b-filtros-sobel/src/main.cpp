// Capítulo 67, proyecto 67b: media 3x3 y Sobel, vistos en el navegador.
// http://<IP>/stream?vista=original|media|sobel|bordes
// «bordes» es Sobel binarizado con el umbral de Otsu de su histograma.
// Cada imagen procesada se comprime a JPEG (fmt2jpg) y va por MJPEG.
#include <Arduino.h>
#include "esp_http_server.h"
#include "img_converters.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "placa_camara.h"
#include "red.h"
#include "vision.h"

constexpr int ANCHO = 320, ALTO = 240;  // QVGA
uint8_t* suave = nullptr;               // media 3x3
uint8_t* bordes = nullptr;              // Sobel

// Procesa un fotograma y devuelve la imagen pedida.
const uint8_t* procesar(const uint8_t* gris, const char* vista,
                        int64_t& us) {
  int64_t t0 = esp_timer_get_time();
  const uint8_t* res = gris;
  if (strcmp(vista, "media") == 0) {
    vision::media3x3(gris, suave, ANCHO, ALTO);
    res = suave;
  } else if (strcmp(vista, "sobel") == 0 ||
             strcmp(vista, "bordes") == 0) {
    vision::media3x3(gris, suave, ANCHO, ALTO);  // menos ruido
    vision::sobel(suave, bordes, ANCHO, ALTO);
    if (vista[0] == 'b') {
      uint32_t h[256];
      vision::histograma(bordes, ANCHO * ALTO, h);
      vision::umbralizar(bordes, bordes, ANCHO * ALTO,
                         vision::umbralOtsu(h));
    }
    res = bordes;
  }
  us = esp_timer_get_time() - t0;
  return res;
}

esp_err_t stream(httpd_req_t* req) {
  char consulta[32] = "", vista[12] = "sobel";
  httpd_req_get_url_query_str(req, consulta, sizeof consulta);
  httpd_query_key_value(consulta, "vista", vista, sizeof vista);
  httpd_resp_set_type(req, "multipart/x-mixed-replace;boundary=f");
  uint32_t cuenta = 0;
  while (true) {
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) {
      return ESP_FAIL;
    }
    int64_t usProceso;
    const uint8_t* img = procesar(fb->buf, vista, usProceso);
    int64_t t0 = esp_timer_get_time();
    uint8_t* jpg = nullptr;
    size_t largo = 0;
    bool ok = fmt2jpg((uint8_t*)img, ANCHO * ALTO, ANCHO, ALTO,
                      PIXFORMAT_GRAYSCALE, 70, &jpg, &largo);
    esp_camera_fb_return(fb);
    int64_t usJpeg = esp_timer_get_time() - t0;
    if (!ok) {
      return ESP_FAIL;
    }
    char cab[72];
    int n = snprintf(cab, sizeof cab, "\r\n--f\r\nContent-Type: "
                     "image/jpeg\r\nContent-Length: %u\r\n\r\n", largo);
    esp_err_t r = httpd_resp_send_chunk(req, cab, n);
    if (r == ESP_OK) {
      r = httpd_resp_send_chunk(req, (const char*)jpg, largo);
    }
    free(jpg);
    if (r != ESP_OK) {
      return r;
    }
    if (++cuenta % 20 == 0) {
      Serial.printf("%s: proceso %lld us, JPEG %lld us\n", vista,
                    usProceso, usJpeg);
    }
  }
}

void setup() {
  Serial.begin(115200);
  if (iniciarCamara(PIXFORMAT_GRAYSCALE, FRAMESIZE_QVGA, 2) != ESP_OK) {
    return;
  }
  suave = (uint8_t*)ps_malloc(ANCHO * ALTO);
  bordes = (uint8_t*)ps_malloc(ANCHO * ALTO);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
}

void loop() {
  static bool servidor = false;
  if (red::mantener() && !servidor) {
    httpd_handle_t h = nullptr;
    httpd_config_t c = HTTPD_DEFAULT_CONFIG();
    c.stack_size = 8192;               // fmt2jpg usa bastante pila
    if (httpd_start(&h, &c) == ESP_OK) {
      httpd_uri_t u = {"/stream", HTTP_GET, stream, nullptr};
      httpd_register_uri_handler(h, &u);
    }
    servidor = true;
    Serial.printf("http://%s/stream?vista=sobel\n",
                  WiFi.localIP().toString().c_str());
  }
  delay(20);
}
