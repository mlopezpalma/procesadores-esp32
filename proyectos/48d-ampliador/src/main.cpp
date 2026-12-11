// Capítulo 48 — Ampliador de alcance: un router Zigbee enchufado cuya
// única función es reenviar tramas y adoptar dispositivos finales como
// hijos.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ZCZR
#error "Compila con -DZIGBEE_MODE_ZCZR y la partición zigbee_zczr.csv"
#endif
#include "Zigbee.h"

// LED RGB de la placa (WS2812) en C6-DevKitC-1 y H2-DevKitM-1
constexpr uint8_t PIN_LED = 8;
constexpr uint8_t PIN_BOTON = 9;  // BOOT 3 s: reinicio de fábrica
// por defecto 10 (ZIGBEE_DEFAULT_ROUTER_CONFIG)
constexpr uint8_t MAX_HIJOS = 20;

ZigbeeRangeExtender ampliador(1);

// Identify: el LED parpadea en azul
void identificar(uint16_t segundos) {
  rgbLedWrite(PIN_LED, 0, 0, segundos && (millis() / 300) % 2 ? 40 : 0);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  ampliador.setManufacturerAndModel("LibroESP32", "LibroAmpliador48d");
  ampliador.onIdentify(identificar);
  Zigbee.addEndpoint(&ampliador);
  esp_zb_cfg_t cfg = ZIGBEE_DEFAULT_ROUTER_CONFIG();
  cfg.nwk_cfg.zczr_cfg.max_children = MAX_HIJOS;
  if (!Zigbee.begin(&cfg)) ESP.restart();
  Serial.print("Buscando red");
  while (!Zigbee.connected()) {
    Serial.print('.');
    delay(100);
  }
  Serial.printf("\nRouter 0x%04x en el canal %u\n",
                esp_zb_get_short_address(),
                esp_zb_get_current_channel());
}

void loop() {
  static uint32_t ultimo = 0, pulsado = 0;
  // cada 30 s, cuántos vecinos e hijos tiene
  if (millis() - ultimo > 30000) {
    ultimo = millis();
    esp_zb_nwk_info_iterator_t it = ESP_ZB_NWK_INFO_ITERATOR_INIT;
    esp_zb_nwk_neighbor_info_t v;
    uint8_t hijos = 0, vecinos = 0;
    esp_zb_lock_acquire(portMAX_DELAY);
    while (esp_zb_nwk_get_next_neighbor(&it, &v) == ESP_OK) {
      vecinos++;
      if (v.relationship == ESP_ZB_NWK_RELATIONSHIP_CHILD) hijos++;
    }
    esp_zb_lock_release();
    Serial.printf("Vecinos %u, hijos %u de %u\n", vecinos, hijos,
                  MAX_HIJOS);
  }
  if (digitalRead(PIN_BOTON) == LOW) {
    if (!pulsado) pulsado = millis();
    if (millis() - pulsado > 3000) Zigbee.factoryReset();
  } else {
    pulsado = 0;
  }
  delay(20);
}
