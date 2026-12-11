// web.cpp — servidor HTTP de ESP-IDF (esp_http_server) en el núcleo
// 0. Tres rutas, todas con usuario y clave (HTTP Basic):
//   /            página mínima que muestra el estado y la última foto
//   /estado      el mismo JSON que se publica por MQTT
//   /ultima.jpg  la última foto de un evento (no hay vídeo en vivo)
// Basic solo codifica la clave en base64: úsalo en tu red local o
// detrás de una VPN, nunca abierto a Internet (capítulo 60).
#include "web.h"
#include <Arduino.h>
#include "esp_http_server.h"
#include "mbedtls/base64.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "almacen.h"
#include "compartido.h"
#include "protocolo.h"

namespace web {

static char esperado[96];               // «Basic <base64(u:c)>»

static bool autorizado(httpd_req_t* r) {
  char cab[96] = "";
  if (httpd_req_get_hdr_value_str(r, "Authorization", cab,
                                  sizeof cab) == ESP_OK &&
      strcmp(cab, esperado) == 0)
    return true;
  httpd_resp_set_status(r, "401 Unauthorized");
  httpd_resp_set_hdr(r, "WWW-Authenticate",
                     "Basic realm=\"camara\", charset=\"UTF-8\"");
  httpd_resp_send(r, nullptr, 0);
  return false;
}

static const char PAGINA[] =
    "<!doctype html><meta charset=utf-8><title>Cámara</title>"
    "<meta name=viewport content='width=device-width'>"
    "<h1>Cámara 76a</h1><pre id=e></pre><img id=f width=320>"
    "<script>async function v(){e.textContent=await(await "
    "fetch('estado')).text();f.src='ultima.jpg?'+Date.now()}"
    "v();setInterval(v,5000)</script>";

static esp_err_t raiz(httpd_req_t* r) {
  if (!autorizado(r)) return ESP_OK;
  httpd_resp_set_type(r, "text/html; charset=utf-8");
  return httpd_resp_send(r, PAGINA, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t json(httpd_req_t* r) {
  if (!autorizado(r)) return ESP_OK;
  char b[160];
  vigilancia::jsonEstado(b, sizeof b, estado.armada, estado.privada,
                         estado.persona, estado.eventos,
                         estado.sdLibreMb, estado.msInferencia);
  httpd_resp_set_type(r, "application/json");
  return httpd_resp_send(r, b, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t foto(httpd_req_t* r) {
  if (!autorizado(r)) return ESP_OK;
  uint8_t* jpg;
  const size_t n = almacen::copiarUltima(&jpg);
  if (n == 0) return httpd_resp_send_404(r);
  httpd_resp_set_type(r, "image/jpeg");
  httpd_resp_set_hdr(r, "Cache-Control", "no-store");
  const esp_err_t e = httpd_resp_send(r, (const char*)jpg, n);
  free(jpg);
  return e;
}

void iniciar() {
  char par[64];
  size_t n = 0;
  snprintf(par, sizeof par, "%s:%s", WEB_USUARIO, WEB_CLAVE);
  strcpy(esperado, "Basic ");           // 6 caracteres y el base64
  mbedtls_base64_encode((unsigned char*)esperado + 6,
                        sizeof esperado - 6, &n,
                        (const unsigned char*)par, strlen(par));
  httpd_handle_t s = nullptr;
  httpd_config_t c = HTTPD_DEFAULT_CONFIG();
  c.core_id = 0;
  if (httpd_start(&s, &c) != ESP_OK) return;
  const httpd_uri_t rutas[] = {{"/", HTTP_GET, raiz, nullptr},
                               {"/estado", HTTP_GET, json, nullptr},
                               {"/ultima.jpg", HTTP_GET, foto,
                                nullptr}};
  for (const auto& u : rutas) httpd_register_uri_handler(s, &u);
}

}  // namespace web
