// WPA2-Enterprise con eduroam: PEAP o TTLS, con el certificado de la
// CA y el nombre del servidor comprobados. Firma de WiFi.begin() para
// empresa en el núcleo 3.3.13 (WiFiSTA.h):
//   begin(ssid, metodo, identidad, usuario, clave, ca_pem,
//         cert_cliente, clave_cliente, fase2_ttls, canal, bssid,
//         conectar)
#include <Arduino.h>
#include <WiFi.h>
#include <esp_eap_client.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  bool conCA = strlen(EAP_CA_PEM) > 0;
  if (conCA) {
    // Se pasa la longitud con el nulo final, como pide mbedTLS al
    // leer un PEM; por eso el CA no se pasa a begin() (usa strlen).
    esp_eap_client_set_ca_cert((const uint8_t*)EAP_CA_PEM,
                               strlen(EAP_CA_PEM) + 1);
    esp_eap_client_set_domain_name(EAP_DOMINIO);
  } else {
    Serial.println("AVISO: sin CA no se comprueba el servidor; "
                   "solo para una prueba en casa");
  }
  wpa2_auth_method_t metodo =
      EAP_USAR_TTLS ? WPA2_AUTH_TTLS : WPA2_AUTH_PEAP;
  int fase2 = EAP_USAR_TTLS ? ESP_EAP_TTLS_PHASE2_PAP : -1;
  WiFi.begin(EAP_SSID, metodo, EAP_IDENTIDAD, EAP_USUARIO, EAP_CLAVE,
             nullptr, nullptr, nullptr, fase2);
  Serial.printf("conectando a %s con %s...\n", EAP_SSID,
                EAP_USAR_TTLS ? "TTLS/PAP" : "PEAP/MSCHAPv2");
}

void loop() {
  static uint32_t ultimo = 0;
  static wl_status_t previo = WL_IDLE_STATUS;
  wl_status_t s = WiFi.status();
  if (s != previo) {
    previo = s;
    if (s == WL_CONNECTED) {
      Serial.printf("conectada: IP %s, RSSI %d dBm\n",
                    WiFi.localIP().toString().c_str(), WiFi.RSSI());
    } else {
      Serial.printf("estado %d\n", (int)s);
    }
  }
  if (millis() - ultimo > 30000) {
    ultimo = millis();
    if (s != WL_CONNECTED) WiFi.reconnect();
  }
}
