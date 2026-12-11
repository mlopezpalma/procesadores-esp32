// radio.cpp — ESP-NOW con la API de ESP-IDF 5.5 (el callback de envío
// recibe esp_now_send_info_t). Primero prueba el canal guardado; si
// no hay ACK, recorre del 1 al 13.
#include "radio.h"
#include <Arduino.h>
#include <WiFi.h>
#include "esp_now.h"
#include "esp_wifi.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

namespace radio {

constexpr uint32_t ESPERA_ACK_MS = 30;   // por canal probado
static const uint8_t PASARELA[6] = PASARELA_MAC;
static volatile int resultado = -1;      // -1 espera, 0 no, 1 sí

static void alEnviar(const esp_now_send_info_t*,
                     esp_now_send_status_t st) {
  resultado = st == ESP_NOW_SEND_SUCCESS ? 1 : 0;
}

static bool enCanal(uint8_t c, const uint8_t* d, size_t n) {
  esp_wifi_set_channel(c, WIFI_SECOND_CHAN_NONE);
  resultado = -1;
  if (esp_now_send(PASARELA, d, n) != ESP_OK) return false;
  const uint32_t t0 = millis();
  while (resultado < 0 && millis() - t0 < ESPERA_ACK_MS) delay(1);
  return resultado == 1;
}

bool enviar(const uint8_t* datos, size_t n, uint8_t& canal) {
  WiFi.mode(WIFI_STA);                   // radio sin conectar a nada
  if (esp_now_init() != ESP_OK) return false;
  esp_now_register_send_cb(alEnviar);
  esp_now_peer_info_t par = {};
  memcpy(par.peer_addr, PASARELA, 6);
  par.channel = 0;                       // el canal actual de la radio
  par.ifidx = WIFI_IF_STA;
  esp_now_add_peer(&par);
  bool ok = canal != 0 && enCanal(canal, datos, n);
  for (uint8_t c = 1; c <= 13 && !ok; c++) {
    ok = enCanal(c, datos, n);
    if (ok) canal = c;
  }
  if (!ok) canal = 0;                    // la próxima vez, búsqueda
  return ok;
}

}  // namespace radio
