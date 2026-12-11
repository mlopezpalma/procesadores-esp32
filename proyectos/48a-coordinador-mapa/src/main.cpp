// Capítulo 48 — Coordinador Zigbee en un C6 o un H2, con el mapa de la
// red. Crea la red en el canal elegido, la abre para que se unan nodos
// y, cada minuto, escribe por el puerto serie su tabla de vecinos y
// pide la de cada router (Mgmt_Lqi_req). Las líneas «ENLACE;…» las
// convierte en mapa python/zigbee/mapa.py.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ZCZR
#error "Compila con -DZIGBEE_MODE_ZCZR y la partición zigbee_zczr.csv"
#endif
#include "Zigbee.h"

constexpr uint8_t PIN_BOTON = 9;  // BOOT: abre la red 180 s
// libre de los WiFi 1, 6 y 11 (cálculo del capítulo 47)
constexpr uint8_t CANAL = 25;
constexpr uint8_t ABIERTA_S = 180;
constexpr uint32_t MAPA_MS = 60000;

// Un endpoint mínimo para que el coordinador tenga Basic e Identify
ZigbeeRangeExtender nodo(1);

const char *tipo(uint8_t t) {
  switch (t) {
    case ESP_ZB_DEVICE_TYPE_COORDINATOR:
      return "coordinador";
    case ESP_ZB_DEVICE_TYPE_ROUTER:
      return "router";
    case ESP_ZB_DEVICE_TYPE_ED:
      return "final";
    default:
      return "desconocido";
  }
}

// Respuesta de un router a Mgmt_Lqi_req: su tabla de vecinos, por
// trozos
void alRecibirLqi(const esp_zb_zdo_mgmt_lqi_rsp_t *r, void *ctx) {
  uint16_t origen = (uint16_t)(uintptr_t)ctx;
  if (r->status != ESP_ZB_ZDP_STATUS_SUCCESS) {
    Serial.printf("Mgmt_Lqi a 0x%04x: error %u\n", origen, r->status);
    return;
  }
  for (uint8_t i = 0; i < r->neighbor_table_list_count; i++) {
    const auto &v = r->neighbor_table_list[i];
    Serial.printf("ENLACE;0x%04x;0x%04x;%s;%u\n", origen,
                  v.network_addr, tipo(v.device_type), v.lqi);
  }
  uint8_t siguiente = r->start_index + r->neighbor_table_list_count;
  // faltan entradas: pide el trozo siguiente
  if (siguiente < r->neighbor_table_entries) {
    esp_zb_zdo_mgmt_lqi_req_param_t p = {.start_index = siguiente,
                                         .dst_addr = origen};
    esp_zb_zdo_mgmt_lqi_req(&p, alRecibirLqi, ctx);
  }
}

void volcarMapa() {
  Serial.printf("MAPA canal %u PAN 0x%04x\n",
                esp_zb_get_current_channel(), esp_zb_get_pan_id());
  esp_zb_nwk_info_iterator_t it = ESP_ZB_NWK_INFO_ITERATOR_INIT;
  esp_zb_nwk_neighbor_info_t v;
  esp_zb_lock_acquire(portMAX_DELAY);
  while (esp_zb_nwk_get_next_neighbor(&it, &v) == ESP_OK) {
    Serial.printf("ENLACE;0x0000;0x%04x;%s;%u;%d\n", v.short_addr,
                  tipo(v.device_type), v.lqi, v.rssi);
    // los routers tienen su propia tabla
    if (v.device_type == ESP_ZB_DEVICE_TYPE_ROUTER) {
      esp_zb_zdo_mgmt_lqi_req_param_t p = {.start_index = 0,
                                           .dst_addr = v.short_addr};
      esp_zb_zdo_mgmt_lqi_req(&p, alRecibirLqi,
                              (void *)(uintptr_t)v.short_addr);
    }
  }
  esp_zb_lock_release();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  nodo.setManufacturerAndModel("LibroESP32", "LibroCoordinador48a");
  Zigbee.addEndpoint(&nodo);
  Zigbee.setPrimaryChannelMask(1UL << CANAL);
  Zigbee.setRebootOpenNetwork(ABIERTA_S);
  if (!Zigbee.begin(ZIGBEE_COORDINATOR)) ESP.restart();
  Serial.printf("Coordinador: canal %u, PAN 0x%04x, red abierta %u s\n",
                esp_zb_get_current_channel(), esp_zb_get_pan_id(),
                ABIERTA_S);
}

void loop() {
  static uint32_t ultimo = 0;
  if (millis() - ultimo > MAPA_MS) {
    ultimo = millis();
    volcarMapa();
  }
  if (digitalRead(PIN_BOTON) == LOW) {
    Zigbee.openNetwork(ABIERTA_S);
    Serial.printf("Red abierta %u s\n", ABIERTA_S);
    while (digitalRead(PIN_BOTON) == LOW) delay(10);
  }
  delay(20);
}
