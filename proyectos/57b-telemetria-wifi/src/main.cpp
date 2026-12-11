// Capítulo 57b — La telemetría de 57a por WiFi, por tres caminos:
//   MQTT  esp32pc/<id>/medida     JSON cada periodo (QoS 0)
//         esp32pc/<id>/orden      «led 1», «periodo 500» (QoS 1)
//         esp32pc/<id>/respuesta  «ok led 1» o «error ...»
//         esp32pc/<id>/estado     online / offline (retain y will)
//   UDP   el mismo JSON por difusión al puerto 4210
//   HTTP  GET /api/medida (JSON) y POST /api/orden (texto)
// Al otro lado: repo/python/esp32pc (mqtt.py, udp.py, http.py).
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <WebServer.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

constexpr uint16_t PUERTO_UDP = 4210;
espMqttClient mqtt;
WiFiUDP udp;
WebServer web(80);
String base, idPlaca, idCliente, temaEstado;   // vivas: el
                                  // cliente guarda los punteros
volatile bool desconectado = true;
uint32_t periodoMs = 1000, ultimoIntento = 0;
bool led = false;
char pendiente[32];               // orden llegada por MQTT...
volatile bool hayOrden = false;   // ...y quién tiene el búfer

String medidaJson() {
  char j[96];
  snprintf(j, sizeof j,
           "{\"id\":\"%s\",\"t_ms\":%lu,\"temp\":%.2f,\"led\":%d}",
           idPlaca.c_str(), (unsigned long)millis(),
           temperatureRead(), led);
  return String(j);
}

// «led 1» o «periodo 500» -> respuesta de texto. Misma sintaxis
// por MQTT y por HTTP; en serie, 57a la lleva en binario.
String ejecutar(String orden) {
  orden.trim();
  int esp = orden.indexOf(' ');
  String cod = orden.substring(0, esp);
  long valor = esp > 0 ? orden.substring(esp + 1).toInt() : -1;
  if (cod == "led" && (valor == 0 || valor == 1)) {
    led = valor;
#ifdef RGB_BUILTIN
    rgbLedWrite(RGB_BUILTIN, 0, 0, led ? 40 : 0);
#endif
  } else if (cod == "periodo" && valor >= 50 && valor <= 60000) {
    periodoMs = valor;
  } else {
    return "error " + orden;
  }
  return "ok " + cod + " " + String(valor);
}

void alRecibir(const espMqttClientTypes::MessageProperties &,
               const char *, const uint8_t *datos, size_t largo,
               size_t indice, size_t total) {
  // tarea del cliente: solo copia; la orden se ejecuta en loop()
  if (hayOrden || indice != 0 || largo != total || total >= 32)
    return;
  memcpy(pendiente, datos, largo);
  pendiente[largo] = 0;
  hayOrden = true;                // ahora el búfer es de loop()
}

void alConectar(bool) {
  desconectado = false;
  mqtt.subscribe((base + "/orden").c_str(), 1);
  mqtt.publish(temaEstado.c_str(), 1, true, "online");
}

void alDesconectar(espMqttClientTypes::DisconnectReason) {
  desconectado = true;
}

void setup() {
  Serial.begin(115200);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  idPlaca = red::idPlaca();
  base = "esp32pc/" + idPlaca;
  idCliente = "esp32pc-" + idPlaca;
  temaEstado = base + "/estado";
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(idCliente.c_str())
      .setKeepAlive(15)
      .setWill(temaEstado.c_str(), 1, true, "offline")
      .onConnect(alConectar)
      .onDisconnect(alDesconectar)
      .onMessage(alRecibir);
#ifdef MQTT_USUARIO                // broker con usuario: el id
  mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);  // de la placa
#endif
  web.on("/api/medida", HTTP_GET, [] {
    web.send(200, "application/json", medidaJson());
  });
  web.on("/api/orden", HTTP_POST, [] {
    String r = ejecutar(web.arg("plain"));    // cuerpo de texto
    web.send(r.startsWith("ok") ? 200 : 400, "text/plain", r);
  });
  web.begin();
  Serial.printf("57b: placa %s; temas %s/...\n", idPlaca.c_str(),
                base.c_str());
}

void loop() {
  static uint32_t t = 0;
  bool wifi = red::mantener();
  if (wifi && desconectado && millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();               // no bloquea
  }
  web.handleClient();
  if (hayOrden) {
    String r = ejecutar(pendiente);
    hayOrden = false;             // el búfer vuelve a la tarea MQTT
    String tema = base + "/respuesta";
    mqtt.publish(tema.c_str(), 1, false, r.c_str());
  }
  if (wifi && millis() - t >= periodoMs) {
    t = millis();
    String j = medidaJson();
    if (!desconectado) mqtt.publish((base + "/medida").c_str(), 0,
                                    false, j.c_str());
    udp.beginPacket(IPAddress(255, 255, 255, 255), PUERTO_UDP);
    udp.print(j);                 // difusión: la oye toda la red
    udp.endPacket();
  }
  delay(2);
}
