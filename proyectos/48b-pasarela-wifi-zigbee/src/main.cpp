// Capítulo 48 — Pasarela WiFi–Zigbee: la pila Zigbee corre en este
// ESP32-S3 (o ESP32) y la radio 802.15.4 es un ESP32-H2 o C6 con el
// firmware ot_rcp, unido por UART. La pasarela crea la red Zigbee
// (coordinador), da la hora por el cluster Time a los dispositivos
// (sincronizada por NTP a través de la WiFi) y lista los nodos.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ZCZR
#error "Compila con -DZIGBEE_MODE_ZCZR y la partición zigbee_zczr.csv"
#endif
#include <WiFi.h>
#include <esp_sntp.h>
#include "Zigbee.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

// UART0 es el monitor serie
constexpr uart_port_t UART_RCP = UART_NUM_1;
constexpr uint8_t PIN_RCP_RX = 4;  // ← TX del H2 (GPIO24, U0TXD)
constexpr uint8_t PIN_RCP_TX = 5;  // → RX del H2 (GPIO23, U0RXD)
constexpr uint8_t ENDPOINT = 1;
constexpr int32_t DESFASE_S = 3600;  // UTC+1 para el cluster Time

ZigbeeGateway pasarela(ENDPOINT);
struct tm hora = {};
volatile bool horaNueva = false;

// La llama SNTP cada vez que sincroniza la hora
void alSincronizar(struct timeval *) { horaNueva = true; }

void setup() {
  Serial.begin(115200);
  bool conWifi = strlen(WIFI_SSID) > 0;
  if (conWifi) {
    // no se espera: la conexión sigue en segundo plano
    WiFi.begin(WIFI_SSID, WIFI_CLAVE);
    sntp_set_time_sync_notification_cb(alSincronizar);
    configTzTime(ZONA_HORARIA, "pool.ntp.org", "time.nist.gov");
  } else {
    Serial.println("Sin WIFI_SSID: pasarela solo Zigbee, sin hora");
  }

  pasarela.setManufacturerAndModel("LibroESP32", "LibroPasarela48b");
  pasarela.addTimeCluster(hora, DESFASE_S);
  Zigbee.addEndpoint(&pasarela);
  Zigbee.setRebootOpenNetwork(180);

  // La radio no está en este chip: la pila habla Spinel por UART con el
  // RCP a 460 800 baudios
  esp_zb_radio_config_t radio = ZIGBEE_DEFAULT_UART_RCP_RADIO_CONFIG();
  radio.radio_uart_config.port = UART_RCP;
  radio.radio_uart_config.rx_pin = (gpio_num_t)PIN_RCP_RX;
  radio.radio_uart_config.tx_pin = (gpio_num_t)PIN_RCP_TX;
  Zigbee.setRadioConfig(radio);

  if (!Zigbee.begin(ZIGBEE_COORDINATOR)) {
    Serial.println(
        "Zigbee no arranca: ¿el RCP tiene ot_rcp y los cables TX/RX "
        "cruzados?");
    delay(1000);
    ESP.restart();
  }
  Serial.printf("Red Zigbee en el canal %u, PAN 0x%04x\n",
                esp_zb_get_current_channel(), esp_zb_get_pan_id());
}

void loop() {
  static uint32_t ultimo = 0;
  // pasa la hora de NTP al cluster Time
  if (horaNueva && getLocalTime(&hora, 0)) {
    horaNueva = false;
    pasarela.setTime(hora);
    Serial.println(&hora,
                   "Hora NTP en el cluster Time: %d/%m/%Y %H:%M:%S");
  }
  if (millis() - ultimo > 30000) {
    ultimo = millis();
    Serial.printf("WiFi %s, IP %s\n",
                  WiFi.isConnected() ? "conectada" : "sin conexión",
                  WiFi.localIP().toString().c_str());
    // Vecinos directos de la pasarela (hijos y routers cercanos)
    esp_zb_nwk_info_iterator_t it = ESP_ZB_NWK_INFO_ITERATOR_INIT;
    esp_zb_nwk_neighbor_info_t v;
    esp_zb_lock_acquire(portMAX_DELAY);
    while (esp_zb_nwk_get_next_neighbor(&it, &v) == ESP_OK) {
      Serial.printf("  vecino 0x%04x tipo %u LQI %u RSSI %d dBm\n",
                    v.short_addr, v.device_type, v.lqi, v.rssi);
    }
    esp_zb_lock_release();
  }
  delay(20);
}
