// avisos.cpp — tarea de red del núcleo 0. Mantiene la WiFi (red.h del
// capítulo 66), la hora por NTP y MQTT con espMqttClient: último
// deseo «offline», estado retenido, eventos con QoS 1, fotos sin
// retener, órdenes y descubrimiento de Home Assistant. Lee también
// el interruptor de privacidad y enciende el LED de aviso.
#include "avisos.h"
#include <WiFi.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "compartido.h"
#include "pines.h"
#include "protocolo.h"
#include "red.h"

using namespace vigilancia;

namespace avisos {

static espMqttClient mqtt(1, 0);        // su tarea, en el núcleo 0
static String base, id, tDisp, tEstado, tEvento, tFoto, tOrden;
static volatile bool conectado = false, cambio = true;

static void alConectar(bool) {
  conectado = true;
  cambio = true;                        // re-publica el estado
  mqtt.publish(tDisp.c_str(), 1, true, "online");
  mqtt.subscribe(tOrden.c_str(), 1);
  // Descubrimiento «por dispositivo» (MQTT avanzado): sensor binario
  // de presencia, una cámara (la última foto) y un interruptor.
  String u = "vig_" + id, c = "{\"dev\":{\"ids\":[\"" + u +
      "\"],\"name\":\"Cámara " + id + "\",\"mf\":\"Libro ESP32\","
      "\"mdl\":\"76a\"},\"o\":{\"name\":\"libro-esp32\"},"
      "\"avty_t\":\"" + tDisp + "\",\"qos\":1,\"cmps\":{"
      "\"persona\":{\"p\":\"binary_sensor\",\"uniq_id\":\"" + u +
      "_p\",\"name\":\"Persona\",\"dev_cla\":\"occupancy\","
      "\"stat_t\":\"" + tEstado + "\",\"val_tpl\":"
      "\"{{ 'ON' if value_json.persona else 'OFF' }}\"},"
      "\"foto\":{\"p\":\"camera\",\"uniq_id\":\"" + u + "_f\","
      "\"name\":\"Última foto\",\"t\":\"" + tFoto + "\"},"
      "\"armada\":{\"p\":\"switch\",\"uniq_id\":\"" + u + "_a\","
      "\"name\":\"Armada\",\"cmd_t\":\"" + tOrden + "\","
      "\"pl_on\":\"armar\",\"pl_off\":\"desarmar\",\"stat_t\":\"" +
      tEstado + "\",\"val_tpl\":"
      "\"{{ 'armar' if value_json.armada else 'desarmar' }}\"}}}";
  String tc = "homeassistant/device/" + u + "/config";
  mqtt.publish(tc.c_str(), 1, true, c.c_str());
}

static void alDesconectar(espMqttClientTypes::DisconnectReason) {
  conectado = false;
}

static void alRecibir(const espMqttClientTypes::MessageProperties&,
                      const char*, const uint8_t* d, size_t n, size_t,
                      size_t) {
  String o;
  o.concat((const char*)d, n);          // la carga no acaba en '\0'
  if (o == "armar") estado.armada = true;
  if (o == "desarmar") estado.armada = false;
  cambio = true;
}

bool publicarFoto(const uint8_t* jpg, size_t largo) {
  if (!conectado) return false;
  return mqtt.publish(tFoto.c_str(), 1, false, jpg, largo) != 0;
}

static void publicarEstado() {
  char b[160];
  jsonEstado(b, sizeof b, estado.armada, estado.privada,
             estado.persona, estado.eventos, estado.sdLibreMb,
             estado.msInferencia);
  mqtt.publish(tEstado.c_str(), 1, true, b);
}

static void tareaRed(void*) {
  uint32_t ultimoIntento = 0, ultimoEstado = 0;
  bool persona = false;
  for (;;) {
    // Interruptor: a GND = privado. El LED luce solo si se analiza.
    const bool privada = digitalRead(PIN_PRIVACIDAD) == LOW;
    if (privada != estado.privada) cambio = true;
    estado.privada = privada;
    digitalWrite(PIN_AVISO, !privada && estado.armada);
    if (persona != estado.persona) cambio = true;
    persona = estado.persona;

    const bool wifi = red::mantener();
    if (wifi && !conectado && millis() - ultimoIntento > 5000) {
      ultimoIntento = millis();
      mqtt.connect();
    }
    Aviso a;
    while (xQueueReceive(colaAvisos, &a, 0) == pdTRUE) {
      char b[128];
      jsonEvento(b, sizeof b, a.evento, a.inicio ? "inicio" : "fin",
                 a.t, a.p, a.fotos, a.durS);
      Serial.println(b);
      if (conectado) mqtt.publish(tEvento.c_str(), 1, false, b);
    }
    if (conectado && (cambio || millis() - ultimoEstado > 60000)) {
      cambio = false;
      ultimoEstado = millis();
      publicarEstado();
    }
    vTaskDelay(pdMS_TO_TICKS(50));
  }
}

void iniciar() {
  pinMode(PIN_PRIVACIDAD, INPUT_PULLUP);
  pinMode(PIN_AVISO, OUTPUT);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  configTzTime(ZONA_HORARIA, "pool.ntp.org");
  id = red::idPlaca();
  base = String(RAIZ) + "/" + id + "/" + SERVICIO;
  tDisp = base + T_DISPONIBLE;
  tEstado = base + T_ESTADO;
  tEvento = base + T_EVENTO;
  tFoto = base + T_FOTO;
  tOrden = base + T_ORDEN;
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(id.c_str())
      .setWill(tDisp.c_str(), 1, true, "offline")
      .onConnect(alConectar)
      .onDisconnect(alDesconectar)
      .onMessage(alRecibir);
  if (strlen(MQTT_USUARIO) > 0)
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  Serial.printf("Temas en %s/...\n", base.c_str());
  xTaskCreatePinnedToCore(tareaRed, "red", 6144, nullptr, 2, nullptr,
                          0);
}

}  // namespace avisos
