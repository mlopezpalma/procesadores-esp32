// Capítulo 68, proyecto 68e — La cámara en el ESP32, la red en el PC.
// El ESP32 sirve la cámara como vídeo MJPEG en http://IP/flujo (una
// sucesión de JPEG en una respuesta multipart/x-mixed-replace) y
// escucha en http://IP/deteccion?personas=N lo que le devuelve el PC,
// donde python -m tinyml.vision_pc ejecuta un detector YOLOX con
// OpenCV. El servidor es el esp_http_server de ESP-IDF.
#include <Arduino.h>
#include <WiFi.h>
#include <esp_http_server.h>
#include "camara.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#define FRONTERA "fotograma"
static volatile int personas = -1;  // lo último que dijo el PC
static volatile uint32_t ultimoAviso = 0;

// Envía JPEG sin parar mientras el cliente siga conectado.
static esp_err_t flujo(httpd_req_t* req) {
  httpd_resp_set_type(req,
                      "multipart/x-mixed-replace;boundary=" FRONTERA);
  char cab[80];
  for (;;) {
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) return ESP_FAIL;
    int n = snprintf(cab, sizeof cab,
                     "\r\n--" FRONTERA
                     "\r\nContent-Type: image/jpeg\r\n"
                     "Content-Length: %u\r\n\r\n",
                     unsigned(fb->len));
    esp_err_t r = httpd_resp_send_chunk(req, cab, n);
    if (r == ESP_OK)
      r = httpd_resp_send_chunk(req, (const char*)fb->buf, fb->len);
    esp_camera_fb_return(fb);
    if (r != ESP_OK) return r;  // el cliente se fue
  }
}

// /deteccion?personas=N: el resultado que calcula el PC.
static esp_err_t deteccion(httpd_req_t* req) {
  char consulta[32], valor[8];
  if (httpd_req_get_url_query_str(req, consulta, sizeof consulta) ==
          ESP_OK &&
      httpd_query_key_value(consulta, "personas", valor,
                            sizeof valor) == ESP_OK) {
    personas = atoi(valor);
    ultimoAviso = millis();
  }
  return httpd_resp_send(req, "ok", HTTPD_RESP_USE_STRLEN);
}

static esp_err_t portada(httpd_req_t* req) {
  static const char html[] =
      "<!doctype html><meta charset=utf-8><title>ESP32</title>"
      "<h1>Cámara</h1><img src=/flujo "
      "style='width:100%;max-width:640px'>";
  httpd_resp_set_type(req, "text/html");
  return httpd_resp_send(req, html, HTTPD_RESP_USE_STRLEN);
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  // JPEG en VGA (640×480), calidad 12: buen compromiso entre tamaño y
  // nitidez
  if (!iniciarCamara(PIXFORMAT_JPEG, FRAMESIZE_VGA, 12)) {
    Serial.println("La cámara no arranca");
    while (true) delay(1000);
  }
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  while (WiFi.status() != WL_CONNECTED) delay(200);
  httpd_config_t conf = HTTPD_DEFAULT_CONFIG();
  conf.max_open_sockets = 3;
  httpd_handle_t servidor = nullptr;
  httpd_start(&servidor, &conf);
  const httpd_uri_t rutas[] = {
      {"/", HTTP_GET, portada, nullptr},
      {"/flujo", HTTP_GET, flujo, nullptr},
      {"/deteccion", HTTP_GET, deteccion, nullptr}};
  for (auto& r : rutas) httpd_register_uri_handler(servidor, &r);
  Serial.printf("Vídeo en http://%s/flujo\n",
                WiFi.localIP().toString().c_str());
}

void loop() {
  static uint32_t ultimo = 0;
  if (millis() - ultimo < 1000) return;  // un informe por segundo
  ultimo = millis();
  if (personas < 0 || millis() - ultimoAviso > 3000)
    Serial.println("Sin noticias del PC");
  else
    Serial.printf("El PC ve %d personas\n", personas);
}
