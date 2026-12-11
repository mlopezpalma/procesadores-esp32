// WiFi + MQTT con espMqttClient, o casa simulada si no hay red.
// Las funciones de retorno de MQTT corren en la tarea del cliente:
// no tocan LVGL, solo escriben en la cola.
#include "red.h"
#include <WiFi.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

static QueueHandle_t cola;
static espMqttClient mqtt(1, 0);        // prioridad 1, núcleo 0
static bool simulado = true;
static bool simEstado[N_INTERRUPTORES];

static void alMensaje(const espMqttClientTypes::MessageProperties&,
                      const char* tema, const uint8_t* datos,
                      size_t n, size_t, size_t) {
  String t(tema), v((const char*)datos, n);
  Mensaje m = {-1, false, 0};
  if (t == TEMA_TEMP) {
    m.valor = v.toFloat();
  } else {
    for (int i = 0; i < N_INTERRUPTORES; i++) {
      if (t == String(TEMA_INT[i]) + "/estado") m.interruptor = i;
    }
    if (m.interruptor < 0) return;
    m.encendido = v == "ON";
  }
  xQueueSend(cola, &m, 0);
}

static void alConectar(bool) {
  mqtt.subscribe(TEMA_TEMP, 0);
  for (auto t : TEMA_INT) {
    mqtt.subscribe((String(t) + "/estado").c_str(), 1);
  }
}

// Casa simulada: temperatura que oscila y aparatos que obedecen
static void tareaSimulada(void*) {
  for (uint32_t k = 0;; k++) {
    Mensaje m = {-1, false, 21.5f + 1.5f * sinf(k / 30.0f)};
    xQueueSend(cola, &m, 0);
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}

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
    xTaskCreatePinnedToCore(tareaSimulada, "casa", 3072, nullptr, 1,
                            nullptr, 0);
    return;
  }
  mqtt.setServer(MQTT_SERVIDOR, MQTT_PUERTO);
  if (strlen(MQTT_USUARIO)) {
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  }
  mqtt.onConnect(alConectar);
  mqtt.onMessage(alMensaje);
  mqtt.connect();
}

void redOrdenar(int i, bool encender) {
  if (simulado) {                         // el aparato responde ya
    simEstado[i] = encender;
    Mensaje m = {(int8_t)i, encender, 0};
    xQueueSend(cola, &m, 0);
    return;
  }
  mqtt.publish((String(TEMA_INT[i]) + "/set").c_str(), 1, false,
               encender ? "ON" : "OFF");
}

const char* redEstado() {
  if (simulado) return "SIMULADO";
  return mqtt.connected() ? "MQTT conectado" : "MQTT sin conexion";
}
