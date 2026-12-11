// Tarea de telemetría (núcleo 0, prioridad baja): mantiene la WiFi y
// el cliente espMqttClient, publica el estado cada 500 ms en JSON y
// atiende órdenes de texto. Temas, con <id> sacado de la MAC:
//   robot/<id>/disponible  online | offline (retenido, last will)
//   robot/<id>/telemetria  JSON (QoS 0)
//   robot/<id>/orden       parar | manual | auto | rearmar (QoS 1)
// Cada 5 notificaciones BLE (cada 100 ms) va un mensaje MQTT.
#include <WiFi.h>
#include <espMqttClient.h>
#include "compartido.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

static espMqttClient mqtt;
static String base;            // «robot/a1b2c3/»
static String temaDisp;        // fijo: setWill guarda el puntero
static const char* NOMBRES[] = {"espera", "manual", "sigue_linea",
                                "busca_linea", "obstaculo", "persona",
                                "fallo"};

static void alRecibir(const espMqttClientTypes::MessageProperties&,
                      const char*, const uint8_t* datos, size_t largo,
                      size_t, size_t) {
  const String t = String((const char*)datos).substring(0, largo);
  robot::Orden o = t == "parar"     ? robot::PARAR
                   : t == "manual"  ? robot::ORDEN_MANUAL
                   : t == "auto"    ? robot::ORDEN_AUTO
                   : t == "rearmar" ? robot::REARMAR
                                    : robot::NINGUNA;
  if (o != robot::NINGUNA) conCerrojo([&] { comp.orden = o; });
}

static void alConectar(bool) {
  mqtt.subscribe((base + "orden").c_str(), 1);
  mqtt.publish(temaDisp.c_str(), 1, true, "online");
}

static void json(const Compartido& c, char* s, size_t n) {
  snprintf(s, n,
           "{\"t\":%lu,\"estado\":\"%s\",\"motivo\":%u,\"x\":%.3f,"
           "\"y\":%.3f,\"th\":%.3f,\"v\":%.3f,\"w\":%.3f,"
           "\"w_imu\":%.3f,\"e\":%.2f,\"d_obst\":%.3f,"
           "\"d_persona\":%.2f,\"bat_v\":%.2f,\"bat_a\":%.3f,"
           "\"incl\":%.1f,\"us\":[%lu,%lu,%lu,%lu]}",
           (unsigned long)millis(), NOMBRES[c.estado], c.motivo,
           c.pose.x, c.pose.y, c.pose.th, c.v, c.w, c.wGiro, c.eLinea,
           isinf(c.dObst) ? -1.0f : c.dObst,
           isinf(c.dPersona) ? -1.0f : c.dPersona, c.vBateria,
           c.iBateria, c.inclinacion, (unsigned long)c.usControl,
           (unsigned long)c.usVision, (unsigned long)c.usComp,
           (unsigned long)c.usSensores);
}

void tareaTelemetria(void*) {
  uint8_t mac[6];
  WiFi.mode(WIFI_STA);
  WiFi.macAddress(mac);
  char id[7];
  snprintf(id, sizeof id, "%02x%02x%02x", mac[3], mac[4], mac[5]);
  base = String("robot/") + id + "/";
  temaDisp = base + "disponible";
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setWill(temaDisp.c_str(), 1, true, "offline")
      .onConnect(alConectar)
      .onMessage(alRecibir);
  if (strlen(MQTT_USUARIO))
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  if (strlen(WIFI_SSID)) WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  TickType_t ultimo = xTaskGetTickCount();
  uint32_t n = 0;
  char texto[384];
  for (;;) {
    vTaskDelayUntil(&ultimo, pdMS_TO_TICKS(100));
    Compartido c;
    conCerrojo([&] { c = comp; });
    notificarMando(c);                     // BLE a 10 Hz
    if (++n % 5 || !strlen(WIFI_SSID)) continue;
    if (WiFi.status() != WL_CONNECTED) continue;  // reconecta solo
    if (!mqtt.connected()) {
      mqtt.connect();                      // no bloquea
      continue;
    }
    json(c, texto, sizeof texto);
    mqtt.publish((base + "telemetria").c_str(), 0, false, texto);
  }
}
