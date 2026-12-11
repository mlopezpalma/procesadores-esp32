// Capítulo 44, proyecto 44d: sensor con deep sleep por ESP-NOW.
// Despierta, mide, envía 12 bytes a la pasarela y vuelve a dormir.
// El canal de la pasarela (el del router) se busca la primera vez y se
// guarda en la memoria RTC, que sobrevive al deep sleep.
// API: esp_now.h de ESP-IDF 5.5 (el callback de envío recibe un
// esp_now_send_info_t).
#include <Arduino.h>
#include <WiFi.h>
#include "esp_now.h"
#include "esp_sleep.h"
#include "esp_wifi.h"
#include "medida.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t PERIODO_S = 300;     // un envío cada 5 min
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_BATERIA = 34;         // divisor 1:2 en ADC1 (canal 6)
#else
constexpr int PIN_BATERIA = 1;          // ADC1 en S2, S3, C3 y C6
#endif                                  // sin divisor: -1 (envía 0 mV)
constexpr uint32_t ESPERA_ACK_MS = 30;  // por canal probado
const uint8_t PASARELA[6] = PASARELA_MAC;

RTC_DATA_ATTR uint8_t canal = 0;        // 0: aún no se conoce
RTC_DATA_ATTR uint32_t secuencia = 0;
RTC_DATA_ATTR uint16_t activoAnterior = 0;
volatile int resultado = -1;            // -1 esperando, 0 fallo, 1 ok

// ESP-IDF 5.5: el primer argumento es esp_now_send_info_t, no la MAC.
void alEnviar(const esp_now_send_info_t*, esp_now_send_status_t st) {
  resultado = st == ESP_NOW_SEND_SUCCESS ? 1 : 0;
}

bool enviarEnCanal(uint8_t c, const MedidaSensor& m) {
  esp_wifi_set_channel(c, WIFI_SECOND_CHAN_NONE);
  resultado = -1;
  if (esp_now_send(PASARELA, (const uint8_t*)&m, sizeof m) != ESP_OK) {
    return false;
  }
  uint32_t t0 = millis();
  while (resultado < 0 && millis() - t0 < ESPERA_ACK_MS) {
    delay(1);
  }
  return resultado == 1;               // la pasarela dio el ACK MAC
}

void dormir() {
  activoAnterior = millis();           // desde el arranque
  esp_sleep_enable_timer_wakeup(uint64_t(PERIODO_S) * 1000000ULL);
  esp_deep_sleep_start();
}

void setup() {
  MedidaSensor m = {};
  m.tipo = MEDIDA_TIPO;
  m.version = MEDIDA_VERSION;
  m.secuencia = ++secuencia;
  m.tempCent = (int16_t)lroundf(temperatureRead() * 100);
  m.bateriaMv = PIN_BATERIA >= 0 ? 2 * analogReadMilliVolts(PIN_BATERIA)
                                 : 0;
  m.activoMs = activoAnterior;

  WiFi.mode(WIFI_STA);           // radio en estación, sin conectar
  esp_now_init();
  esp_now_register_send_cb(alEnviar);
  esp_now_peer_info_t par = {};
  memcpy(par.peer_addr, PASARELA, 6);
  par.channel = 0;                     // 0: el canal actual de la radio
  par.ifidx = WIFI_IF_STA;
  esp_now_add_peer(&par);

  bool ok = canal != 0 && enviarEnCanal(canal, m);
  if (!ok) {                           // primera vez o la red cambió
    for (uint8_t c = 1; c <= 13 && !ok; c++) {
      ok = enviarEnCanal(c, m);
      if (ok) {
        canal = c;
      }
    }
  }
  if (!ok) {
    canal = 0;                         // la próxima vez, búsqueda
  }
  dormir();                            // el monitor serie no se usa:
}                                      // escribir también gasta

void loop() {}
