// Capítulo 44, proyecto 44c: pasarela ESP-NOW → MQTT.
// Se conecta al router por WiFi (el router decide el canal) y recibe
// por ESP-NOW, en ese mismo canal, las medidas de los sensores 44d.
// Cada medida sale por MQTT en libro/espnow/<mac>/medida.
#include <Arduino.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include "esp_now.h"
#include "medida.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

struct Recibida {
  uint8_t mac[6];
  int8_t rssi;
  MedidaSensor m;
};

QueueHandle_t cola;               // del callback (tarea WiFi) a loop
WiFiClient tcp;
PubSubClient mqtt(tcp);
uint32_t ultimoIntento = 0, descartadas = 0;
bool espnowListo = false;

void alRecibir(const esp_now_recv_info_t* info, const uint8_t* d,
               int n) {
  if (n != sizeof(MedidaSensor) || d[0] != MEDIDA_TIPO) {
    return;                             // no es un sensor del libro
  }
  Recibida r;
  memcpy(r.mac, info->src_addr, 6);
  r.rssi = info->rx_ctrl->rssi;
  memcpy(&r.m, d, sizeof r.m);
  if (xQueueSend(cola, &r, 0) != pdTRUE) {
    descartadas++;
  }
}

void setup() {
  Serial.begin(115200);
  cola = xQueueCreate(32, sizeof(Recibida));
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  WiFi.setSleep(false);   // sin modem sleep: la radio escucha siempre
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO);
  Serial.printf("Pasarela, MAC de estación %s\n",
                WiFi.macAddress().c_str());
}

void loop() {
  if (!red::mantener()) {
    return;
  }
  if (!espnowListo) {                   // tras conectar: ya hay canal
    espnowListo = esp_now_init() == ESP_OK &&
                  esp_now_register_recv_cb(alRecibir) == ESP_OK;
    Serial.printf("ESP-NOW en el canal %d del router: %s\n",
                  WiFi.channel(), espnowListo ? "OK" : "error");
  }
  if (!mqtt.connected()) {
    if (millis() - ultimoIntento > 5000) {
      ultimoIntento = millis();
      String id = "pasarela-" + red::idPlaca();
      bool u = strlen(MQTT_USUARIO) > 0;
      mqtt.connect(id.c_str(), u ? MQTT_USUARIO : nullptr,
                   u ? MQTT_CLAVE : nullptr);
    }
    return;                              // la cola guarda lo que llegue
  }
  mqtt.loop();
  Recibida r;
  while (xQueueReceive(cola, &r, 0)) {
    char tema[40], c[128];
    snprintf(tema, sizeof tema,
             "libro/espnow/%02x%02x%02x%02x%02x%02x/medida", r.mac[0],
             r.mac[1], r.mac[2], r.mac[3], r.mac[4], r.mac[5]);
    snprintf(c, sizeof c,
             "{\"temp\":%.2f,\"n\":%lu,\"bat_mv\":%u,\"activo_ms\":%u,"
             "\"rssi\":%d}",
             r.m.tempCent / 100.0, (unsigned long)r.m.secuencia,
             r.m.bateriaMv, r.m.activoMs, r.rssi);
    mqtt.publish(tema, c);
    Serial.printf("%s %s\n", tema, c);
  }
}
