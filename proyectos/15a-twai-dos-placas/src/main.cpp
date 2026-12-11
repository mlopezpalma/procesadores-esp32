// 15a: dos placas por CAN. El mismo programa en las dos: cada una
// envía cada 500 ms una trama con identificador 0x100 + su número
// de nodo (el último byte de su MAC) y un contador, e imprime todo
// lo que recibe de la otra.
#include <Arduino.h>
#include "esp_mac.h"
#include "bus_can.h"

constexpr uint32_t PERIODO_MS = 500;
uint8_t nodo = 0;
uint32_t contador = 0, tEnvio = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  uint8_t mac[6];
  esp_efuse_mac_get_default(mac);
  nodo = mac[5];
  twai_filter_config_t todo = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  if (!arrancarCan(TWAI_MODE_NORMAL, todo, TWAI_ALERT_TX_FAILED)) {
    Serial.println("No arranca el TWAI");
    while (true) delay(1000);
  }
  Serial.printf("Nodo 0x%02X: TX=GPIO%d RX=GPIO%d, %lu bit/s\n", nodo,
                PIN_TX, PIN_RX, (unsigned long)BITRATE);
}

void enviar() {
  twai_message_t m = {};
  m.identifier = 0x100 + nodo;  // identificador estándar (11 bits)
  m.data_length_code = 4;
  memcpy(m.data, &contador, 4);  // little endian
  // cola de 5 tramas: si está llena, no se espera
  esp_err_t r = twai_transmit(&m, 0);
  if (r == ESP_OK) contador++;
  else Serial.printf("transmit: %s\n", esp_err_to_name(r));
}

void loop() {
  if (millis() - tEnvio >= PERIODO_MS) {
    tEnvio = millis();
    enviar();
  }
  twai_message_t m;
  while (twai_receive(&m, 0) == ESP_OK) {  // sin bloquear
    uint32_t valor = 0;
    if (m.data_length_code >= 4) memcpy(&valor, m.data, 4);
    Serial.printf("RX id=0x%03lX dlc=%d contador=%lu\n",
                  (unsigned long)m.identifier, m.data_length_code,
                  (unsigned long)valor);
  }
  uint32_t alertas;
  if (twai_read_alerts(&alertas, 0) == ESP_OK &&
      (alertas & TWAI_ALERT_TX_FAILED))
    Serial.println("Fallo al transmitir: ¿está la otra placa?");
}
