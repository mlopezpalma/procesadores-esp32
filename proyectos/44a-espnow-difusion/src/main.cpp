// Capítulo 44, proyecto 44a: ESP-NOW por difusión.
// Cada placa envía un saludo a FF:FF:FF:FF:FF:FF cada 2 s y escucha
// los de las demás, con su RSSI. Sin router: basta con que todas
// estén en el mismo canal. API: clase ESP_NOW del núcleo 3.3.13.
#include <Arduino.h>
#include <WiFi.h>
#include "ESP32_NOW.h"
#include "esp_mac.h"                 // MACSTR y MAC2STR

constexpr uint8_t CANAL = 6;         // el mismo en todas las placas

// ESP_NOW_Peer tiene send() protegido: se expone en una subclase.
class Difusion : public ESP_NOW_Peer {
 public:
  Difusion() : ESP_NOW_Peer(ESP_NOW.BROADCAST_ADDR, CANAL, WIFI_IF_STA,
                            nullptr) {}
  bool empezar() { return add(); }
  bool enviar(const char* texto) {
    return send((const uint8_t*)texto, strlen(texto) + 1) > 0;
  }
};

Difusion difusion;
uint32_t enviados = 0, recibidos = 0, ultimoEnvio = 0;

// Llega lo que envía una placa que no está registrada como par: aquí,
// todas, porque solo registramos la dirección de difusión.
void alRecibir(const esp_now_recv_info_t* info, const uint8_t* datos,
               int largo, void*) {
  recibidos++;
  bool dif = memcmp(info->des_addr, ESP_NOW.BROADCAST_ADDR, 6) == 0;
  Serial.printf("<- " MACSTR " %s RSSI %d dBm, %d B: %.*s\n",
                MAC2STR(info->src_addr), dif ? "difusión" : "unicast",
                info->rx_ctrl->rssi, largo, largo, (const char*)datos);
}

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);               // ESP-NOW necesita la radio
  WiFi.setChannel(CANAL);
  while (!WiFi.STA.started()) {
    delay(10);
  }
  if (!ESP_NOW.begin() || !difusion.empezar()) {
    Serial.println("ESP-NOW no arranca; reinicio en 5 s");
    delay(5000);
    ESP.restart();
  }
  ESP_NOW.onNewPeer(alRecibir, nullptr);
  Serial.printf("MAC %s, canal %u, ESP-NOW v%d, hasta %d B\n",
                WiFi.macAddress().c_str(), CANAL, ESP_NOW.getVersion(),
                ESP_NOW.getMaxDataLen());
}

void loop() {
  if (millis() - ultimoEnvio >= 2000) {
    ultimoEnvio = millis();
    char texto[48];
    snprintf(texto, sizeof texto, "hola %lu de %s",
             (unsigned long)++enviados, WiFi.macAddress().c_str());
    bool ok = difusion.enviar(texto);
    Serial.printf("-> %s (%s; recibidos %lu)\n", texto,
                  ok ? "en cola" : "error", (unsigned long)recibidos);
  }
  delay(10);
}
