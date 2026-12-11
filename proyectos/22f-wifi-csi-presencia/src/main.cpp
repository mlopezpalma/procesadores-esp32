// Capítulo 22, proyecto 22f — WiFi CSI como radar de presencia. El
// ESP32 se conecta al router y le hace ping 50 veces por segundo; de
// cada respuesta, el hardware entrega la información del estado del
// canal (CSI): amplitud y fase de cada subportadora OFDM. Una persona
// que se mueve cambia los caminos de la señal y la CSI fluctúa. Se
// imprime cada segundo la fluctuación media de las amplitudes.
#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <ping/ping_sock.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr int SUBPORTADORAS = 64;     // L-LTF: 64 pares I/Q (128 B)
constexpr uint32_t PING_MS = 20;      // 50 paquetes por segundo
constexpr float UMBRAL = 0.08f;       // supuesto: ajústalo en tu casa

uint8_t bssid[6];
float previa[SUBPORTADORAS];
volatile float sumaVariacion = 0;
volatile uint32_t paquetes = 0;
portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;

// Se ejecuta en la tarea WiFi: corto y sin imprimir.
static void alRecibirCsi(void*, wifi_csi_info_t* info) {
  if (memcmp(info->mac, bssid, 6) != 0) return;  // solo el router
  int n = min<int>(info->len / 2, SUBPORTADORAS);
  float dif = 0, total = 0;
  for (int k = 0; k < n; k++) {
    float i = info->buf[2 * k + 1], q = info->buf[2 * k];
    float a = sqrtf(i * i + q * q);   // amplitud de la subportadora
    dif += fabsf(a - previa[k]);
    total += a;
    previa[k] = a;
  }
  if (total <= 0) return;
  portENTER_CRITICAL(&cerrojo);
  sumaVariacion += dif / total;       // variación relativa
  paquetes++;
  portEXIT_CRITICAL(&cerrojo);
}

static void activarCsi() {
  wifi_csi_config_t cfg = {};
#if CONFIG_SOC_WIFI_HE_SUPPORT        // C6: configuración de Wi-Fi 6
  cfg.enable = 1;
  cfg.acquire_csi_legacy = 1;
#else                                 // ESP32, S2, S3, C3
  cfg.lltf_en = true;
  cfg.htltf_en = false;
  cfg.stbc_htltf2_en = false;
  cfg.ltf_merge_en = false;
  cfg.channel_filter_en = false;
  cfg.manu_scale = false;
#endif
  ESP_ERROR_CHECK(esp_wifi_set_csi_config(&cfg));
  ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(alRecibirCsi, nullptr));
  ESP_ERROR_CHECK(esp_wifi_set_csi(true));
}

static void empezarPing() {
  esp_ping_config_t cfg = ESP_PING_DEFAULT_CONFIG();
  ip_addr_t router;
  router.type = IPADDR_TYPE_V4;
  router.u_addr.ip4.addr = static_cast<uint32_t>(WiFi.gatewayIP());
  cfg.target_addr = router;
  cfg.count = ESP_PING_COUNT_INFINITE;
  cfg.interval_ms = PING_MS;
  esp_ping_handle_t ping;
  esp_ping_callbacks_t cb = {};
  esp_ping_new_session(&cfg, &cb, &ping);
  esp_ping_start(ping);
}

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);               // sin ahorro: más paquetes
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  Serial.print("Conectando");
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) {
    delay(250);
    Serial.print('.');
  }
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println(" sin conexión: revisa secretos.h");
    return;
  }
  memcpy(bssid, WiFi.BSSID(), 6);
  Serial.printf(" canal %d, RSSI %d dBm\n", WiFi.channel(),
                WiFi.RSSI());
  activarCsi();
  empezarPing();
}

void loop() {
  static uint32_t ultimo = 0;
  if (millis() - ultimo < 1000) return;
  ultimo = millis();
  portENTER_CRITICAL(&cerrojo);
  float media = paquetes ? sumaVariacion / paquetes : 0;
  uint32_t n = paquetes;
  sumaVariacion = 0;
  paquetes = 0;
  portEXIT_CRITICAL(&cerrojo);
  Serial.printf("%lu paquetes CSI/s  fluctuación %.3f  %s\n",
                (unsigned long)n, media,
                media > UMBRAL ? "MOVIMIENTO" : "quieto");
}
