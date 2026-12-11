// WiFi + NTP + MQTT. Las funciones de espMqttClient corren en su
// tarea: no tocan LVGL, copian el mensaje en la cola y vuelven.
#include "red.h"
#include <WiFi.h>
#include <espMqttClient.h>
#include <time.h>
#include "panel_logica.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

static QueueHandle_t cola;
static espMqttClient mqtt(1, 0);        // prioridad 1, núcleo 0
static bool simulado = true;
static void encolar(const char* tema, const char* carga);

static void alMensaje(const espMqttClientTypes::MessageProperties&,
                      const char* tema, const uint8_t* datos,
                      size_t n, size_t indice, size_t total) {
  if (indice != 0 || n != total) return; // troceado: no cabe
  MensajeMqtt m{};
  strlcpy(m.tema, tema, sizeof m.tema);
  memcpy(m.carga, datos, min(n, sizeof m.carga - 1));
  xQueueSend(cola, &m, 0);              // llena: se pierde
}

static void alConectar(bool) {
  char t[96];
  for (int n = 0; panel_suscripcion(n, t, sizeof t); n++) {
    mqtt.subscribe(t, 1);               // los retenidos llegan ya
  }
}

#include "casa_simulada.h"

void redIniciar(QueueHandle_t entrada) {
  cola = entrada;
  if (strlen(WIFI_SSID) > 0) {
    WiFi.begin(WIFI_SSID, WIFI_CLAVE);
    const uint32_t t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 15000) {
      delay(100);                        // solo en el arranque
    }
    simulado = WiFi.status() != WL_CONNECTED;
  }
  if (simulado) {
    casaSimuladaIniciar(encolar);
    return;
  }
  configTzTime(ZONA_HORARIA, "pool.ntp.org");
  mqtt.setServer(MQTT_SERVIDOR, MQTT_PUERTO);
  mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  mqtt.setClientId("panel-salon");
  mqtt.onConnect(alConectar);
  mqtt.onMessage(alMensaje);
  mqtt.connect();
}

static void encolar(const char* tema, const char* carga) {
  MensajeMqtt m{};
  strlcpy(m.tema, tema, sizeof m.tema);
  strlcpy(m.carga, carga, sizeof m.carga);
  xQueueSend(cola, &m, 0);
}

void redPublicar(const char* tema, const char* carga) {
  if (simulado) {
    casaSimuladaOrden(tema, carga);
    return;
  }
  mqtt.publish(tema, 1, false, carga);  // órdenes: QoS 1, sin retain
}

const char* redEstado() {
  if (simulado) return "SIMULADO";
  return mqtt.connected() ? "MQTT conectado" : "MQTT sin conexión";
}

bool redHora(uint32_t* sDia, char* hhmm) {
  if (simulado) {                       // reloj acelerado ×60
    const uint32_t s = (millis() / 1000 * 60 + 8 * 3600) % 86400;
    *sDia = s;
    sprintf(hhmm, "%02lu:%02lu", (unsigned long)(s / 3600),
            (unsigned long)(s / 60 % 60));
    return true;
  }
  const time_t ahora = time(nullptr);
  if (ahora < 1700000000) return false; // aún sin NTP
  struct tm t;
  localtime_r(&ahora, &t);
  *sDia = t.tm_hour * 3600 + t.tm_min * 60 + t.tm_sec;
  strftime(hhmm, 6, "%H:%M", &t);
  return true;
}
