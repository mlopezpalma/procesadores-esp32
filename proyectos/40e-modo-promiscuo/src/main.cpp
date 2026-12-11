// Modo promiscuo: cuenta tramas, bytes y dispositivos distintos por
// canal, SIN guardar ni mostrar direcciones MAC. Cada MAC se mezcla
// con una sal aleatoria que se cambia en cada ventana y solo se
// guarda el resultado en una tabla que se borra al acabar la ventana.
// Aviso legal: la MAC de un móvil es un dato personal (RGPD y
// LOPDGDD). Usa este programa solo para contar, en tu red o con
// permiso, y no lo modifiques para guardar o enviar direcciones.
#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_random.h>

constexpr int CANAL_MIN = 1, CANAL_MAX = 13;
constexpr uint32_t VENTANA_MS = 1000;      // tiempo en cada canal
constexpr int HUECOS = 256;                // tabla de huellas

struct Cuenta {
  uint32_t tramas, bytes, distintos;
  int32_t rssiSuma;
};
Cuenta cuenta;
uint32_t huellas[HUECOS];                  // 0 = hueco libre
uint32_t sal;
portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;

// FNV-1a de 32 bits sobre sal + MAC: no se puede deshacer sin la
// sal, y la sal se tira al cambiar de canal.
uint32_t huella(const uint8_t* mac) {
  uint32_t h = 2166136261u ^ sal;
  for (int i = 0; i < 6; i++) h = (h ^ mac[i]) * 16777619u;
  return h ? h : 1;
}

// Se ejecuta en la tarea del WiFi (no es una interrupción): corto.
void alRecibir(void* buf, wifi_promiscuous_pkt_type_t t) {
  auto* p = (wifi_promiscuous_pkt_t*)buf;
  if (p->rx_ctrl.sig_len < 24) return;     // sin cabecera 802.11
  const uint8_t* emisor = p->payload + 10; // dirección 2: quien emite
  uint32_t h = huella(emisor);
  portENTER_CRITICAL(&cerrojo);
  cuenta.tramas++;
  cuenta.bytes += p->rx_ctrl.sig_len;
  cuenta.rssiSuma += p->rx_ctrl.rssi;
  int k = h % HUECOS;                      // sondeo lineal
  for (int i = 0; i < HUECOS; i++, k = (k + 1) % HUECOS) {
    if (huellas[k] == h) break;            // ya contado
    if (huellas[k] == 0) {
      huellas[k] = h;
      cuenta.distintos++;
      break;
    }
  }
  portEXIT_CRITICAL(&cerrojo);
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  wifi_promiscuous_filter_t f = {
      .filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT |
                     WIFI_PROMIS_FILTER_MASK_DATA};
  esp_wifi_set_promiscuous_filter(&f);
  esp_wifi_set_promiscuous_rx_cb(alRecibir);
  esp_wifi_set_promiscuous(true);
  Serial.println("canal  tramas/s  kB/s  RSSI medio  emisores");
}

void loop() {
  static int canal = CANAL_MIN;
  static uint32_t inicio = 0;
  if (inicio != 0 && millis() - inicio < VENTANA_MS) return;
  Cuenta c;
  portENTER_CRITICAL(&cerrojo);
  c = cuenta;
  cuenta = {};
  memset(huellas, 0, sizeof huellas);      // se olvidan las huellas
  sal = esp_random();                      // y se cambia la sal
  portEXIT_CRITICAL(&cerrojo);
  if (inicio != 0) {
    float s = (millis() - inicio) / 1000.0f;
    Serial.printf("%5d  %8.0f  %4.1f  %10.0f  %8lu\n", canal,
                  c.tramas / s, c.bytes / s / 1000.0f,
                  c.tramas ? (float)c.rssiSuma / c.tramas : 0.0f,
                  c.distintos);
    canal = canal >= CANAL_MAX ? CANAL_MIN : canal + 1;
  }
  esp_wifi_set_channel(canal, WIFI_SECOND_CHAN_NONE);
  inicio = millis();
}
