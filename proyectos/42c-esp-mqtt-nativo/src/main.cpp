// Capítulo 42, proyecto 42c: cliente esp-mqtt de ESP-IDF desde Arduino.
// El cliente vive en su propia tarea, se reconecta solo y avisa por
// eventos. Si existe include/tls_placa.h, verifica el broker con la
// CA propia y se identifica con certificado de cliente (TLS mutuo).
#include <Arduino.h>
#include <WiFi.h>
#include "mqtt_client.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#if __has_include("tls_placa.h")
#include "tls_placa.h"        // CA_PEM, CERT_PEM y CLAVE_PEM
#define CON_TLS 1
#else
#define CON_TLS 0
#endif
#include "red.h"

constexpr uint32_t PERIODO_MS = 10000;
esp_mqtt_client_handle_t cliente = nullptr;
String base, temaDisp, temaTemp, temaSet;
volatile bool conectado = false;
uint32_t ultimaMedida = 0;

// Manejador de eventos: corre en la tarea del cliente MQTT.
void alEvento(void* arg, esp_event_base_t b, int32_t id, void* datos) {
  auto* ev = static_cast<esp_mqtt_event_handle_t>(datos);
  switch (static_cast<esp_mqtt_event_id_t>(id)) {
    case MQTT_EVENT_CONNECTED:
      conectado = true;
      Serial.printf("MQTT: conectado (sesión presente %d)\n",
                    ev->session_present);
      esp_mqtt_client_publish(cliente, temaDisp.c_str(), "online", 0,
                              1, 1);
      esp_mqtt_client_subscribe(cliente, temaSet.c_str(), 1);
      break;
    case MQTT_EVENT_DISCONNECTED:
      conectado = false;
      Serial.println("MQTT: desconectado; reintenta solo");
      break;
    case MQTT_EVENT_PUBLISHED:          // PUBACK (QoS 1) o PUBCOMP
      Serial.printf("MQTT: confirmado msg_id=%d\n", ev->msg_id);
      break;
    case MQTT_EVENT_DATA:               // ev->topic NO acaba en '\0'
      Serial.printf("<- %.*s %.*s\n", ev->topic_len, ev->topic,
                    ev->data_len, ev->data);
      break;
    case MQTT_EVENT_ERROR:
      if (ev->error_handle->error_type ==
          MQTT_ERROR_TYPE_TCP_TRANSPORT) {
        Serial.printf("MQTT: error TLS/TCP 0x%x, errno %d\n",
                      ev->error_handle->esp_tls_last_esp_err,
                      ev->error_handle->esp_transport_sock_errno);
      }
      break;
    default:
      break;
  }
}

void setup() {
  Serial.begin(115200);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  base = "libro/" + red::idPlaca();
  temaDisp = base + "/estado";
  temaTemp = base + "/temperatura";
  temaSet = base + "/rele/set";
  static String idCliente = "nativo-" + red::idPlaca();

  esp_mqtt_client_config_t cfg = {};  // a cero: valores por defecto
  cfg.broker.address.uri = MQTT_URI;
  cfg.credentials.client_id = idCliente.c_str();
  if (strlen(MQTT_USUARIO) > 0) {
    cfg.credentials.username = MQTT_USUARIO;
    cfg.credentials.authentication.password = MQTT_CLAVE;
  }
#if CON_TLS
  cfg.broker.verification.certificate = CA_PEM;  // ¿es mi broker?
  cfg.credentials.authentication.certificate = CERT_PEM;  // soy yo
  cfg.credentials.authentication.key = CLAVE_PEM;
#endif
  cfg.session.keepalive = 15;
  cfg.session.last_will.topic = temaDisp.c_str();
  cfg.session.last_will.msg = "offline";
  cfg.session.last_will.qos = 1;
  cfg.session.last_will.retain = 1;
  cfg.network.reconnect_timeout_ms = 5000;
  cliente = esp_mqtt_client_init(&cfg);
  esp_mqtt_client_register_event(cliente, MQTT_EVENT_ANY, alEvento,
                                 nullptr);
  esp_mqtt_client_start(cliente);      // arranca su tarea
  Serial.printf("Broker %s, TLS %s\n", MQTT_URI,
                CON_TLS ? "con certificados" : "no");
}

void loop() {
  red::mantener();
  if (conectado && millis() - ultimaMedida >= PERIODO_MS) {
    ultimaMedida = millis();
    char carga[48];
    snprintf(carga, sizeof carga, "{\"temp\":%.1f}", temperatureRead());
    // enqueue no espera a la red: deja el mensaje en la «outbox»
    int id = esp_mqtt_client_enqueue(cliente, temaTemp.c_str(), carga,
                                     0, 1, 0, true);
    Serial.printf("-> %s (msg_id %d, outbox %d B)\n", carga, id,
                  esp_mqtt_client_get_outbox_size(cliente));
  }
  delay(10);
}
