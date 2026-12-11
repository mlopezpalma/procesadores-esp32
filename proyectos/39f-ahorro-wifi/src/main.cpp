// Ahorro de energía con WiFi conectado: sin ahorro, modem sleep
// mínimo (despierta en cada DTIM) y máximo (cada «listen interval»),
// y TWT de WiFi 6 en el C6. Se elige por el monitor serie:
//   n = sin ahorro, m = mínimo, x = máximo, t = TWT (solo C6)
// Mide la corriente con un amperímetro en serie (PRUEBA.md).
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <esp_wifi.h>
#if CONFIG_SOC_WIFI_HE_SUPPORT
#include <esp_wifi_he.h>
#endif
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint16_t INTERVALO_ESCUCHA = 10;  // en balizas (≈ 1 s)
constexpr uint32_t PERIODO_ENVIO_MS = 10000;
constexpr uint16_t PUERTO_UDP = 3334;
WiFiUDP udp;

void modo(wifi_ps_type_t ps, const char* nombre) {
  esp_wifi_set_ps(ps);
  Serial.printf("modo de ahorro: %s\n", nombre);
}

#if CONFIG_SOC_WIFI_HE_SUPPORT
// Pide al AP un acuerdo TWT individual: despertar cada
// mantisa·2^exponente µs = 10000·2^10 µs ≈ 10,2 s y estar
// despierta al menos 32·256 µs ≈ 8,2 ms.
void pedirTWT() {
  wifi_itwt_setup_config_t c = {};
  c.setup_cmd = TWT_REQUEST;
  c.trigger = 1;
  c.flow_type = 0;              // anunciado
  c.flow_id = 0;
  c.wake_invl_expn = 10;
  c.wake_invl_mant = 10000;
  c.wake_duration_unit = 0;     // unidades de 256 µs
  c.min_wake_dura = 32;
  c.twt_id = 0;
  c.timeout_time_ms = 5000;
  esp_wifi_set_ps(WIFI_PS_MIN_MODEM);
  esp_err_t r = esp_wifi_sta_itwt_setup(&c);
  Serial.printf("TWT pedido: %s (el AP debe ser WiFi 6)\n",
                esp_err_to_name(r));
}
#endif

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE, 0, nullptr, false);  // sin conectar
  wifi_config_t cfg;
  esp_wifi_get_config(WIFI_IF_STA, &cfg);
  cfg.sta.listen_interval = INTERVALO_ESCUCHA;  // para el modo máximo
  esp_wifi_set_config(WIFI_IF_STA, &cfg);
  esp_wifi_connect();
  Serial.println("conectando; órdenes: n, m, x, t");
}

void loop() {
  static bool listo = false;
  static uint32_t ultimo = 0;
  if (!listo && WiFi.isConnected()) {
    listo = true;
    Serial.printf("IP %s, RSSI %d dBm\n",
                  WiFi.localIP().toString().c_str(), WiFi.RSSI());
    modo(WIFI_PS_MIN_MODEM, "mínimo (cada DTIM)");
  }
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'n') modo(WIFI_PS_NONE, "sin ahorro");
    if (c == 'm') modo(WIFI_PS_MIN_MODEM, "mínimo (cada DTIM)");
    if (c == 'x') modo(WIFI_PS_MAX_MODEM, "máximo (listen interval)");
#if CONFIG_SOC_WIFI_HE_SUPPORT
    if (c == 't') pedirTWT();
#else
    if (c == 't') Serial.println("TWT: esta variante no es WiFi 6");
#endif
  }
  // Un datagrama cada 10 s: el tráfico típico de un sensor.
  if (listo && millis() - ultimo > PERIODO_ENVIO_MS) {
    ultimo = millis();
    udp.beginPacket(IPAddress(255, 255, 255, 255), PUERTO_UDP);
    udp.printf("vivo %lu", millis() / 1000);
    udp.endPacket();
  }
}
