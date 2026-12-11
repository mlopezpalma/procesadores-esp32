// Capítulo 48 — Escáner de canales: qué redes Zigbee hay, cuánta
// energía hay en cada canal 802.15.4 y, en el C6, qué redes WiFi hay.
// Con todo ello recomienda un canal.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ED
#error "Compila con -DZIGBEE_MODE_ED y la partición zigbee.csv"
#endif
#include "Zigbee.h"
#if SOC_WIFI_SUPPORTED
#include <WiFi.h>
#endif

// canales 11…26
constexpr uint32_t TODOS = ESP_ZB_TRANSCEIVER_ALL_CHANNELS_MASK;
// (2⁵ + 1)·15,36 ms por canal, según IEEE 802.15.4
constexpr uint8_t DURACION = 5;
// máscara de 802.11b, la más ancha
constexpr float ANCHO_WIFI_MHZ = 22;

bool wifiOcupa[14] = {};  // canales WiFi 1…13 vistos
int8_t energia[27];  // dBm por canal 802.15.4
volatile bool energiaLista = false;

int centro154(int k) {
  return 2405 + 5 * (k - 11);
}
int centroWifi(int n) {
  return 2407 + 5 * n;
}

bool pisado(int k) {  // ¿algún WiFi visto pisa el canal k?
  for (int n = 1; n <= 13; n++)
    if (wifiOcupa[n] &&
        abs(centro154(k) - centroWifi(n)) < (ANCHO_WIFI_MHZ + 2) / 2)
      return true;
  return false;
}

void alMedirEnergia(esp_zb_zdp_status_t st, uint16_t n,
                    esp_zb_energy_detect_channel_info_t *info) {
  for (uint16_t i = 0; i < n; i++)
    if (info[i].channel_number <= 26)
      energia[info[i].channel_number] = info[i].energy_detected;
  energiaLista = true;
}

void setup() {
  Serial.begin(115200);
  delay(2000);  // tiempo para abrir el monitor serie
#if SOC_WIFI_SUPPORTED
  // 1) WiFi primero y después se apaga: comparte radio y antena con el
  // 802.15.4
  WiFi.mode(WIFI_STA);
  int redes = WiFi.scanNetworks();
  Serial.printf("WiFi: %d redes\n", redes);
  for (int i = 0; i < redes; i++) {
    Serial.printf("  canal %2ld  %4ld dBm  %s\n", WiFi.channel(i),
                  WiFi.RSSI(i), WiFi.SSID(i).c_str());
    if (WiFi.channel(i) >= 1 && WiFi.channel(i) <= 13)
      wifiOcupa[WiFi.channel(i)] = true;
  }
  WiFi.scanDelete();
  WiFi.mode(WIFI_OFF);
#else
  Serial.println("Este chip no tiene WiFi: solo 802.15.4");
#endif
  // 2) Zigbee como dispositivo final, sin unirse a nada
  Zigbee.setTimeout(1000);
  Zigbee.begin(ZIGBEE_END_DEVICE);
  Zigbee.scanNetworks(TODOS, DURACION);
}

enum Fase { ESCANEO, ENERGIA, PAUSA };
Fase fase = ESCANEO;
uint32_t inicioPausa = 0;

void mostrarEnergia() {
  int mejor = 0;
  Serial.println("Canal  MHz   energía  ¿WiFi encima?");
  for (int k = 11; k <= 26; k++) {
    Serial.printf("  %2d   %4d  %4d dBm  %s\n", k, centro154(k),
                  energia[k], pisado(k) ? "sí" : "no");
    if (!pisado(k) && (!mejor || energia[k] < energia[mejor]))
      mejor = k;
  }
  if (mejor)
    Serial.printf("Recomendado: canal %d\n", mejor);
  else
    Serial.println("Todos con WiFi encima: el de menos energía");
}

void loop() {
  if (fase == ESCANEO) {
    int16_t n = Zigbee.scanComplete();
    if (n == ZB_SCAN_FAILED) Zigbee.scanNetworks(TODOS, DURACION);
    if (n >= 0) {
      Serial.printf("Zigbee: %d redes\n", n);
      zigbee_scan_result_t *r = Zigbee.getScanResult();
      for (int i = 0; i < n; i++)
        Serial.printf("  canal %2u  PAN 0x%04x  admite nodos: %s\n",
                      r[i].logic_channel, r[i].short_pan_id,
                      r[i].permit_joining ? "sí" : "no");
      Zigbee.scanDelete();
      // 3) Energía en cada canal (detección de energía, ED)
      esp_zb_lock_acquire(portMAX_DELAY);
      esp_zb_zdo_energy_detect_request(TODOS, DURACION, alMedirEnergia);
      esp_zb_lock_release();
      fase = ENERGIA;
    }
  } else if (fase == ENERGIA && energiaLista) {
    energiaLista = false;
    mostrarEnergia();
    inicioPausa = millis();
    fase = PAUSA;
  } else if (fase == PAUSA && millis() - inicioPausa > 30000) {
    Zigbee.scanNetworks(TODOS, DURACION);  // otra vuelta cada 30 s
    fase = ESCANEO;
  }
  delay(100);
}
