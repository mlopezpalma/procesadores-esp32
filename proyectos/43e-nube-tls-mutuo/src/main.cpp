// Capítulo 43, proyecto 43e: broker en la nube con TLS mutuo.
// El ESP32 comprueba el certificado del broker con la CA (¿es quien
// dice ser?) y presenta el suyo con su clave privada (¿quién soy?).
// Escrito para AWS IoT Core (pendiente de probar en placa): puerto
// 8883, QoS 0 y 1 (no admite QoS 2), carga máxima de 128 KB.
#include <Arduino.h>
#include <NetworkClientSecure.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <time.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

NetworkClientSecure tls;
PubSubClient mqtt(tls);
uint32_t ultimoIntento = 0, ultimaMedida = 0;
bool hora = false;

void setup() {
  Serial.begin(115200);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  tls.setCACert(NUBE_CA);
  tls.setCertificate(NUBE_CERT);
  tls.setPrivateKey(NUBE_CLAVE);
  mqtt.setServer(NUBE_HOST, NUBE_PUERTO);
  mqtt.setKeepAlive(30);       // AWS sube a 30 s lo que sea menor
  mqtt.setBufferSize(512);
  // Hora por NTP para AWS y los registros; mbedTLS no mira fechas.
  configTzTime("CET-1CEST,M3.5.0,M10.5.0/3", "pool.ntp.org");
}

void loop() {
  if (!red::mantener()) {
    return;
  }
  if (!hora) {
    hora = time(nullptr) > 1700000000;   // ya pasó noviembre de 2023
    return;
  }
  if (!mqtt.connected()) {
    if (millis() - ultimoIntento > 10000) {
      ultimoIntento = millis();
      uint32_t t0 = millis();
      bool ok = mqtt.connect(NUBE_ID);
      char error[96] = "";
      tls.lastError(error, sizeof error);
      Serial.printf("Conexión TLS+MQTT: %s en %lu ms %s\n",
                    ok ? "OK" : "fallo", (unsigned long)(millis() - t0),
                    ok ? "" : error);
    }
    return;
  }
  mqtt.loop();
  if (millis() - ultimaMedida >= 60000) {  // cuida la capa gratuita
    ultimaMedida = millis();
    char c[48];
    snprintf(c, sizeof c, "{\"temp\":%.1f}", temperatureRead());
    String tema = String("libro/") + NUBE_ID + "/temperatura";
    mqtt.publish(tema.c_str(), c);
    Serial.printf("-> %s %s\n", tema.c_str(), c);
  }
}
