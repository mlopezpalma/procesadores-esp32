// Capítulo 44, proyecto 44b: ESP-NOW uno a uno con medida de latencia.
// Las dos placas llevan el mismo programa. Se descubren por difusión,
// se registran como par (cifrado opcional) y la de MAC menor envía un
// ping cada 100 ms; la otra lo devuelve. Cada 100 pings se imprime la
// latencia de ida y vuelta (RTT) y los fallos.
#include <Arduino.h>
#include <WiFi.h>
#include <algorithm>
#include "ESP32_NOW.h"
#include "esp_mac.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint8_t CANAL = 6;
constexpr bool USAR_CIFRADO = true;   // CCMP con la LMK del par
constexpr bool USAR_LR = false;       // modo de largo alcance (LR)
constexpr uint32_t PERIODO_MS = 100;
constexpr int N = 100;                // pings por informe
static_assert(sizeof(CLAVE_PMK) == 17 && sizeof(CLAVE_LMK) == 17,
              "PMK y LMK deben tener exactamente 16 caracteres");

struct __attribute__((packed)) Mensaje {
  uint8_t tipo;                 // 1 descubrimiento, 2 ping, 3 pong
  uint32_t seq;
  int64_t tEnvioUs;                   // reloj del que envía el ping
};

QueueHandle_t entrada;                // mensajes del callback a loop()
volatile uint32_t fallosMac = 0;      // sin ACK de la capa MAC

class Par : public ESP_NOW_Peer {
 public:
  Par(const uint8_t* mac, const uint8_t* lmk, esp_now_rate_config_t* r)
      : ESP_NOW_Peer(mac, CANAL, WIFI_IF_STA, lmk, r) {}
  bool empezar() { return add(); }
  bool enviar(const Mensaje& m) {
    return send((const uint8_t*)&m, sizeof m) == sizeof m;
  }
  void onReceive(const uint8_t* d, size_t n, bool) override {
    if (n == sizeof(Mensaje)) {       // en la tarea WiFi: rápido
      xQueueSend(entrada, d, 0);
    }
  }
  void onSent(bool ok) override {
    if (!ok) {
      fallosMac++;
    }
  }
};

class Difusion : public ESP_NOW_Peer {
 public:
  Difusion() : ESP_NOW_Peer(ESP_NOW.BROADCAST_ADDR, CANAL, WIFI_IF_STA,
                            nullptr) {}
  bool empezar() { return add(); }
  bool enviar(const Mensaje& m) {
    return send((const uint8_t*)&m, sizeof m) == sizeof m;
  }
};

Difusion difusion;
Par* par = nullptr;
bool soyIniciador = false;
esp_now_rate_config_t tasaLR = {};
uint32_t seq = 0, recibidos = 0, ultimoEnvio = 0;
float rtts[N];

// Primer mensaje de una placa desconocida: se registra como par.
void alDescubrir(const esp_now_recv_info_t* info, const uint8_t*,
                 int, void*) {
  if (par != nullptr) {
    return;
  }
  const uint8_t* lmk = USAR_CIFRADO ? (const uint8_t*)CLAVE_LMK
                                    : nullptr;
  par = new Par(info->src_addr, lmk, USAR_LR ? &tasaLR : nullptr);
  if (!par->empezar()) {
    delete par;
    par = nullptr;
    return;
  }
  uint8_t yo[6];
  WiFi.macAddress(yo);
  soyIniciador = memcmp(yo, info->src_addr, 6) < 0;
  Serial.printf("Par " MACSTR " (%s, %s)\n", MAC2STR(info->src_addr),
                soyIniciador ? "inicio yo" : "contesto",
                USAR_CIFRADO ? "cifrado" : "sin cifrar");
}

void informe() {
  std::sort(rtts, rtts + recibidos);
  float mediana = rtts[recibidos / 2];
  float p95 = rtts[(recibidos * 95) / 100];
  Serial.printf("RTT µs: min %.0f  mediana %.0f  p95 %.0f  max %.0f | "
                "perdidos %lu/%d | sin ACK MAC %lu\n",
                rtts[0], mediana, p95, rtts[recibidos - 1],
                (unsigned long)(N - recibidos), N,
                (unsigned long)fallosMac);
  recibidos = 0;
  fallosMac = 0;
}

void setup() {
  Serial.begin(115200);
  entrada = xQueueCreate(16, sizeof(Mensaje));
  WiFi.mode(WIFI_STA);
  WiFi.setChannel(CANAL);
  while (!WiFi.STA.started()) {
    delay(10);
  }
  if (USAR_LR) {                       // LR además de b/g/n
    esp_wifi_set_protocol(WIFI_IF_STA,
                          WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G |
                              WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR);
    tasaLR.phymode = WIFI_PHY_MODE_LR;
    tasaLR.rate = WIFI_PHY_RATE_LORA_250K;
  }
  bool ok = ESP_NOW.begin(USAR_CIFRADO ? (const uint8_t*)CLAVE_PMK
                                       : nullptr);
  if (!ok || !difusion.empezar()) {
    Serial.println("ESP-NOW no arranca");
    delay(5000);
    ESP.restart();
  }
  ESP_NOW.onNewPeer(alDescubrir, nullptr);
  Serial.printf("MAC %s, canal %u%s\n", WiFi.macAddress().c_str(),
                CANAL, USAR_LR ? ", LR" : "");
}

void loop() {
  Mensaje m;
  if (par == nullptr) {                // aún sin par: me anuncio
    if (millis() - ultimoEnvio >= 1000) {
      ultimoEnvio = millis();
      difusion.enviar({1, 0, 0});
    }
  } else if (soyIniciador && millis() - ultimoEnvio >= PERIODO_MS) {
    ultimoEnvio = millis();
    par->enviar({2, ++seq, esp_timer_get_time()});
    if (seq % N == 0 && seq > 0) {
      if (recibidos > 0) {
        informe();
      } else {
        Serial.println("Ningún pong en 100 pings");
      }
    }
  }
  if (xQueueReceive(entrada, &m, pdMS_TO_TICKS(1))) {
    if (m.tipo == 2 && par) {          // ping: se devuelve tal cual
      m.tipo = 3;
      par->enviar(m);
    } else if (m.tipo == 3 && recibidos < N) {
      rtts[recibidos++] = float(esp_timer_get_time() - m.tEnvioUs);
    }
  }
}
