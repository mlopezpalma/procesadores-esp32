// Capítulo 66, proyecto 66d: foto JPEG enviada por MQTT.
// Publica una foto cada PERIODO_MS y cada vez que recibe algo en
// libro/<id>/camara/disparar. La foto va como carga binaria en
// libro/<id>/camara/foto (QoS 1) y sus datos en .../camara/info.
// En el PC la recibe python/camara/recibir_fotos.py.
#include <Arduino.h>
#include <WiFi.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "placa_camara.h"
#include "red.h"

constexpr uint32_t PERIODO_MS = 30000;
espMqttClient mqtt;                    // tarea propia del cliente
String temaFoto, temaInfo, temaDisparo, idCliente;  // vivos siempre
volatile bool conectadoMqtt = false;
volatile bool disparo = false;
uint32_t ultimaFoto = 0, ultimoIntento = 0;

void alConectar(bool) {
  conectadoMqtt = true;
  mqtt.subscribe(temaDisparo.c_str(), 1);
  Serial.println("MQTT: conectado");
}

void alDesconectar(espMqttClientTypes::DisconnectReason) {
  conectadoMqtt = false;
}

void alRecibir(const espMqttClientTypes::MessageProperties&,
               const char*, const uint8_t*, size_t, size_t, size_t) {
  disparo = true;                      // cualquier mensaje dispara
}

void publicarFoto() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    return;
  }
  // publish() copia la carga en su cola (en PSRAM, por su tamaño):
  // el búfer de la cámara se devuelve enseguida.
  uint16_t id = mqtt.publish(temaFoto.c_str(), 1, false, fb->buf,
                             fb->len);
  char info[96];
  snprintf(info, sizeof info,
           "{\"bytes\":%u,\"ancho\":%u,\"alto\":%u,\"id\":%u}",
           fb->len, fb->width, fb->height, id);
  esp_camera_fb_return(fb);
  mqtt.publish(temaInfo.c_str(), 1, false, info);
  Serial.printf("Foto publicada: %s\n", info);
}

void setup() {
  Serial.begin(115200);
  if (iniciarCamara(PIXFORMAT_JPEG, FRAMESIZE_VGA, 2, 12) != ESP_OK) {
    return;
  }
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  String base = "libro/" + red::idPlaca() + "/camara";
  temaFoto = base + "/foto";
  temaInfo = base + "/info";
  temaDisparo = base + "/disparar";
  idCliente = "cam-" + red::idPlaca();  // el cliente guarda el puntero
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(idCliente.c_str())
      .onConnect(alConectar)
      .onDisconnect(alDesconectar)
      .onMessage(alRecibir);
  if (strlen(MQTT_USUARIO) > 0) {
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  }
  Serial.printf("Fotos en %s\n", temaFoto.c_str());
}

void loop() {
  bool wifi = red::mantener();
  if (wifi && !conectadoMqtt && millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();
  }
  bool toca = disparo || millis() - ultimaFoto > PERIODO_MS;
  if (conectadoMqtt && toca) {
    disparo = false;
    ultimaFoto = millis();
    publicarFoto();
  }
  delay(10);
}
