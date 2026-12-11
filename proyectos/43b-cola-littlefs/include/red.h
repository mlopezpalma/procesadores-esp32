// WiFi no bloqueante con reintentos de espera creciente (capítulo 39)
// y un identificador de placa sacado de la MAC.
#pragma once
#include <WiFi.h>

namespace red {

inline uint32_t espera = 500;     // ms hasta el próximo intento
inline uint32_t ultimoIntento = 0;
inline const char* ssid = "";
inline const char* clave = "";

inline void iniciar(const char* s, const char* c) {
  ssid = s;
  clave = c;
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(false);   // los reintentos los llevamos aquí
  if (strlen(ssid) > 0) {
    WiFi.begin(ssid, clave);
  }
  ultimoIntento = millis();
}

// Llamar en cada vuelta de loop(): devuelve true si hay conexión.
inline bool mantener() {
  if (WiFi.status() == WL_CONNECTED) {
    espera = 500;
    return true;
  }
  if (strlen(ssid) > 0 && millis() - ultimoIntento > espera) {
    WiFi.disconnect();
    WiFi.begin(ssid, clave);
    ultimoIntento = millis();
    espera = min<uint32_t>(espera * 2, 30000);  // 0,5 s … 30 s
  }
  return false;
}

// «a1b2c3»: los tres últimos bytes de la MAC de estación.
inline String idPlaca() {
  uint8_t mac[6];
  WiFi.macAddress(mac);
  char id[7];
  snprintf(id, sizeof id, "%02x%02x%02x", mac[3], mac[4], mac[5]);
  return String(id);
}

}  // namespace red
