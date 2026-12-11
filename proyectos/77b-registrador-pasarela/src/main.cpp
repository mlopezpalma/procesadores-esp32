// Capítulo 77, proyecto 77b: pasarela del registrador con IA.
// Se conecta al router (que fija el canal) y escucha ESP-NOW en ese
// mismo canal. El callback de recepción corre en la tarea WiFi: solo
// copia la trama a una cola. loop() la clasifica con pasarela.h y
// publica con espMqttClient:
//   libro/registrador/<nodo>/evento   JSON, QoS 1
//   libro/registrador/<nodo>/estado   normal|anomalia|sin_noticias,
//                                     retenido
//   libro/registrador/pasarela/disponible  online|offline (LWT)
#include <Arduino.h>
#include <WiFi.h>
#include <espMqttClient.h>
#include "esp_now.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "pasarela.h"
#include "red.h"

using namespace registrador;

constexpr uint32_t SILENCIO_MS = 2 * 3600UL * 1000;  // 2 latidos
constexpr char BASE[] = "libro/registrador/";

struct Trama {
  uint8_t mac[6];
  int8_t rssi;
  uint8_t largo;
  uint8_t datos[32];
};

static QueueHandle_t cola;
static espMqttClient mqtt;
static Tabla tabla;
static volatile bool conectado = false;
static bool espnowListo = false;
static uint32_t ultimoIntento = 0, descartadas = 0;
static String tDisp = String(BASE) + "pasarela/disponible";

static void alRecibir(const esp_now_recv_info_t* info,
                      const uint8_t* d, int n) {
  Trama t;
  if (n > int(sizeof t.datos)) return;
  memcpy(t.mac, info->src_addr, 6);
  t.rssi = info->rx_ctrl->rssi;
  t.largo = n;
  memcpy(t.datos, d, n);
  if (xQueueSend(cola, &t, 0) != pdTRUE) descartadas++;
}

static void publicar(const Nodo& x, const char* sub, const char* c,
                     bool retener) {
  char nombre[13], tema[64];
  nombreNodo(x.mac, nombre);
  snprintf(tema, sizeof tema, "%s%s/%s", BASE, nombre, sub);
  mqtt.publish(tema, 1, retener, c);
  Serial.printf("%s %s\n", tema, c);
}

static void atender(const Trama& t) {
  Nodo* x;
  const Resultado r = tabla.recibir(t.mac, t.datos, t.largo,
                                    millis(), &x);
  if (r != NUEVO) return;              // repetido, ajeno o tabla llena
  Evento e;
  memcpy(&e, t.datos, sizeof e);
  char c[200];
  jsonEvento(c, sizeof c, e, t.rssi, *x);
  publicar(*x, "evento", c, false);
  if (e.clase != LATIDO)
    publicar(*x, "estado", nombreClase(e.clase), true);
}

void setup() {
  Serial.begin(115200);
  cola = xQueueCreate(32, sizeof(Trama));
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  WiFi.setSleep(false);   // sin ahorro: la radio escucha siempre
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId("pasarela-77b")
      .setWill(tDisp.c_str(), 1, true, "offline")
      .onConnect([](bool) {
        conectado = true;
        mqtt.publish(tDisp.c_str(), 1, true, "online");
      })
      .onDisconnect([](espMqttClientTypes::DisconnectReason) {
        conectado = false;
      });
  if (strlen(MQTT_USUARIO) > 0)
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  Serial.printf("Pasarela 77b, MAC de estación %s\n",
                WiFi.macAddress().c_str());
}

void loop() {
  if (!red::mantener()) return;
  if (!espnowListo) {                   // tras conectar: ya hay canal
    espnowListo = esp_now_init() == ESP_OK &&
                  esp_now_register_recv_cb(alRecibir) == ESP_OK;
    Serial.printf("ESP-NOW en el canal %d: %s\n", WiFi.channel(),
                  espnowListo ? "OK" : "error");
  }
  if (!conectado) {
    if (millis() - ultimoIntento > 5000) {
      ultimoIntento = millis();
      mqtt.connect();
    }
    delay(10);
    return;                             // la cola guarda lo que llegue
  }
  Trama t;
  while (xQueueReceive(cola, &t, 0) == pdTRUE) atender(t);
  while (Nodo* x = tabla.callado(millis(), SILENCIO_MS))
    publicar(*x, "estado", "sin_noticias", true);
  delay(10);
}
