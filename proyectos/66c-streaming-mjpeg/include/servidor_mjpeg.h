// Servidor HTTP de la cámara con esp_http_server (ESP-IDF):
//   puerto 80: «/» página con la imagen y «/foto» un JPEG suelto;
//   puerto 81: «/stream» MJPEG (multipart/x-mixed-replace).
// Son dos servidores porque cada uno atiende las peticiones de una en
// una y el stream no termina nunca.
#pragma once
#include <Arduino.h>
#include "esp_camera.h"
#include "esp_http_server.h"

namespace mjpeg {

constexpr char FRONTERA[] = "123456789000000000000987654321";
constexpr char TIPO_STREAM[] =
    "multipart/x-mixed-replace;boundary=123456789000000000000987654321";
constexpr char PAGINA[] =
    "<!doctype html><meta name=viewport content='width=device-width'>"
    "<title>Cámara</title><h3>Cámara ESP32</h3>"
    "<img id=v style='max-width:100%'><p><a href=/foto>Foto</a>"
    "<script>v.src='http://'+location.hostname+':81/stream'</script>";

inline volatile float fps = 0;           // último valor medido

inline esp_err_t pagina(httpd_req_t* req) {
  httpd_resp_set_type(req, "text/html; charset=utf-8");
  return httpd_resp_send(req, PAGINA, HTTPD_RESP_USE_STRLEN);
}

inline esp_err_t foto(httpd_req_t* req) {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    return httpd_resp_send_500(req);
  }
  httpd_resp_set_type(req, "image/jpeg");
  httpd_resp_set_hdr(req, "Content-Disposition",
                     "inline; filename=foto.jpg");
  esp_err_t r = httpd_resp_send(req, (const char*)fb->buf, fb->len);
  esp_camera_fb_return(fb);
  return r;
}

// Cada parte: frontera, cabeceras con la longitud y el JPEG.
inline esp_err_t stream(httpd_req_t* req) {
  httpd_resp_set_type(req, TIPO_STREAM);
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  char cab[96];
  int64_t anterior = esp_timer_get_time();
  while (true) {
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) {
      return ESP_FAIL;
    }
    int n = snprintf(cab, sizeof cab,
                     "\r\n--%s\r\nContent-Type: image/jpeg\r\n"
                     "Content-Length: %u\r\n\r\n", FRONTERA, fb->len);
    esp_err_t r = httpd_resp_send_chunk(req, cab, n);
    if (r == ESP_OK) {
      r = httpd_resp_send_chunk(req, (const char*)fb->buf, fb->len);
    }
    esp_camera_fb_return(fb);
    if (r != ESP_OK) {
      return r;                          // el cliente cerró
    }
    int64_t ahora = esp_timer_get_time();
    fps = 0.9f * fps + 0.1f * 1e6f / float(ahora - anterior);
    anterior = ahora;
  }
}

inline void iniciar() {
  httpd_handle_t web = nullptr, video = nullptr;
  httpd_config_t c = HTTPD_DEFAULT_CONFIG();
  if (httpd_start(&web, &c) == ESP_OK) {
    httpd_uri_t u1 = {"/", HTTP_GET, pagina, nullptr};
    httpd_uri_t u2 = {"/foto", HTTP_GET, foto, nullptr};
    httpd_register_uri_handler(web, &u1);
    httpd_register_uri_handler(web, &u2);
  }
  c.server_port = 81;
  c.ctrl_port += 1;                      // cada servidor, su puerto UDP
  if (httpd_start(&video, &c) == ESP_OK) {
    httpd_uri_t u3 = {"/stream", HTTP_GET, stream, nullptr};
    httpd_register_uri_handler(video, &u3);
  }
}

}  // namespace mjpeg
