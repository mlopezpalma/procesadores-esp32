// Capítulo 51, proyecto 51e: pasarela LoRa de un canal hacia MQTT.
// Escucha un solo canal (869,525 MHz, SF9, BW 125 kHz) y publica cada
// trama en libro/lora/<pasarela>/rx como JSON, con el texto, el RSSI,
// la SNR y el error de frecuencia. No es una pasarela LoRaWAN: oye un
// canal y un SF, mientras que un nodo LoRaWAN salta entre 8 canales y
// 6 SF (el capítulo lo explica).
#include <Arduino.h>
#include <WiFi.h>
#include <espMqttClient.h>
#include "radio_placa.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

espMqttClient mqtt;
volatile bool hayTrama = false;
volatile bool desconectado = true;
uint32_t ultimoIntento = 0, recibidas = 0;
String temaRx, temaEstado;

void IRAM_ATTR alAviso() { hayTrama = true; }

// Escapa comillas y barras para que el texto sea un JSON válido.
void aJson(const uint8_t *d, size_t n, char *salida, size_t max) {
  size_t j = 0;
  for (size_t i = 0; i < n && j + 7 < max; i++) {
    char c = d[i];
    if (c == '"' || c == '\\') { salida[j++] = '\\'; salida[j++] = c; }
    else if (c >= 0x20 && c < 0x7F) salida[j++] = c;
    else j += snprintf(salida + j, max - j, "\\u%04x", (uint8_t)c);
  }
  salida[j] = 0;
}

void publicarTrama() {
  uint8_t datos[256];
  size_t n = radio.getPacketLength();
  int16_t e = radio.readData(datos, n);
  float rssi = radio.getRSSI(), snr = radio.getSNR();
  long df = radio.getFrequencyError();
  radio.startReceive();
  if (e != RADIOLIB_ERR_NONE) {
    Serial.printf("Trama descartada (%d)\n", e);
    return;
  }
  char texto[600], json[700];
  aJson(datos, n, texto, sizeof texto);
  snprintf(json, sizeof json,
           "{\"texto\":\"%s\",\"bytes\":%u,\"rssi\":%.1f,\"snr\":%.2f,"
           "\"df_hz\":%ld,\"sf\":%u,\"frecuencia\":%lu}",
           texto, (unsigned)n, rssi, snr, df, FACTOR_SF,
           (unsigned long)FRECUENCIA_HZ);
  recibidas++;
  Serial.println(json);
  if (!desconectado) mqtt.publish(temaRx.c_str(), 0, false, json);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  int16_t e = iniciarRadio();
  if (e != RADIOLIB_ERR_NONE) {
    Serial.printf("La radio no arranca (código %d)\n", e);
    while (true) delay(1000);
  }
  radio.setIrqAction(alAviso);
  radio.startReceive();
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  temaRx = "libro/lora/" + red::idPlaca() + "/rx";
  temaEstado = "libro/lora/" + red::idPlaca() + "/estado";
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setWill(temaEstado.c_str(), 1, true, "offline")
      .onConnect([](bool) {
        desconectado = false;
        mqtt.publish(temaEstado.c_str(), 1, true, "online");
      })
      .onDisconnect([](espMqttClientTypes::DisconnectReason) {
        desconectado = true;
      });
  if (strlen(MQTT_USUARIO) > 0) {
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  }
  Serial.printf("Pasarela de un canal en %s\n", temaRx.c_str());
}

void loop() {
  if (hayTrama) {
    hayTrama = false;
    publicarTrama();
  }
  bool wifi = red::mantener();
  if (wifi && desconectado && millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();
  }
  delay(1);
}
