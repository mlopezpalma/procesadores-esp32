// Capítulo 46f — Provisión del WiFi por BLE con WiFiProv. La primera
// vez, el ESP32 anuncia «PROV_FABRICA» por BLE; con la aplicación
// «ESP BLE Provisioning» (Android o iOS) eliges la red y escribes la
// contraseña, que viaja cifrada (seguridad 1: X25519 + AES-CTR con la
// PoP). El ESP32 la guarda en NVS y en el siguiente arranque se
// conecta sin preguntar. Mantén BOOT 3 s al arrancar para olvidarla.
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiProv.h>

#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if CONFIG_IDF_TARGET_ESP32 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_BOOT = 0;
#else
constexpr int PIN_BOOT = 9;  // C3 y C6
#endif

constexpr char NOMBRE_PROV[] = "PROV_FABRICA";

void alEvento(arduino_event_t* e) {
  switch (e->event_id) {
    case ARDUINO_EVENT_PROV_START:
      Serial.println("[prov] esperando a la aplicación por BLE");
      break;
    case ARDUINO_EVENT_PROV_CRED_RECV:
      // La contraseña no se imprime nunca: solo el nombre de la red.
      Serial.printf("[prov] recibida la red «%s»\n",
                    (const char*)e->event_info.prov_cred_recv.ssid);
      break;
    case ARDUINO_EVENT_PROV_CRED_FAIL:
      Serial.println("[prov] fallo: contraseña mala o red no vista");
      break;
    case ARDUINO_EVENT_PROV_CRED_SUCCESS:
      Serial.println("[prov] credenciales correctas y guardadas");
      break;
    case ARDUINO_EVENT_PROV_END:
      Serial.println("[prov] fin: la radio BLE queda libre");
      break;
    case ARDUINO_EVENT_WIFI_STA_GOT_IP:
      Serial.printf("[wifi] IP %s, RSSI %d dBm\n",
                    WiFi.localIP().toString().c_str(), WiFi.RSSI());
      break;
    case ARDUINO_EVENT_WIFI_STA_DISCONNECTED:
      Serial.println("[wifi] desconectado; el núcleo reintenta");
      break;
    default:
      break;
  }
}

// true si BOOT se mantiene pulsado 3 s seguidos al arrancar.
bool pidenOlvidar() {
  pinMode(PIN_BOOT, INPUT_PULLUP);
  const uint32_t t0 = millis();
  while (digitalRead(PIN_BOOT) == LOW) {
    if (millis() - t0 > 3000) return true;
    delay(10);
  }
  return false;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  const bool olvidar = pidenOlvidar();
  WiFi.onEvent(alEvento);
  WiFi.begin();  // sin SSID: usa el guardado en NVS, si lo hay
  // UUID del servicio de provisión: el de los ejemplos de Espressif,
  // que es el que busca su aplicación.
  uint8_t uuid[16] = {0xb4, 0xdf, 0x5a, 0x1c, 0x3f, 0x6b, 0xf4, 0xbf,
                      0xea, 0x4a, 0x82, 0x03, 0x04, 0x90, 0x1a, 0x02};
  WiFiProv.beginProvision(NETWORK_PROV_SCHEME_BLE,
                          NETWORK_PROV_SCHEME_HANDLER_FREE_BLE,
                          NETWORK_PROV_SECURITY_1, PROV_POP,
                          NOMBRE_PROV, nullptr, uuid, olvidar);
  // Código QR en el monitor: la aplicación lo lee con la cámara.
  WiFiProv.printQR(NOMBRE_PROV, PROV_POP, "ble");
}

void loop() {}
