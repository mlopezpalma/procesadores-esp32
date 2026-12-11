// 62a — API propia para Home Assistant. La placa tiene un relé y un
// pulsador local, y mide su temperatura interna (no la del aire).
//   GET  /api/estado            → JSON con el estado
//   POST /api/rele  {"estado":"ON"|"OFF"|"TOGGLE"}
// Las dos piden «Authorization: Bearer <FICHA_API>».
//   /ws  WebSocket: el cliente manda {"tipo":"auth","ficha":"…"} y
//        recibe el estado al momento de cada cambio y cada 30 s.
#include <Arduino.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <ESPAsyncWebServer.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RELE = 27;      // entrada IN del módulo de relé
constexpr int PIN_PULSADOR = 4;   // pulsador a GND
#else
constexpr int PIN_RELE = 5;
constexpr int PIN_PULSADOR = 4;
#endif
constexpr uint32_t PERIODO_WS_MS = 30000;  // estado aunque no cambie
constexpr uint32_t REBOTE_MS = 50;
constexpr bool RELE_ACTIVO_ALTO = true;  // false: módulo con opto

AsyncWebServer servidor(80);
AsyncWebSocket ws("/ws");
bool rele = false;
uint32_t cambios = 0;             // cuántas veces cambió el relé
volatile bool hayCambio = false;  // lo pone la web, lo lee loop()

String estado() {
  char s[160];
  snprintf(s, sizeof s,
           "{\"tipo\":\"estado\",\"temp\":%.1f,\"rele\":%s,"
           "\"rssi\":%d,\"cambios\":%lu,\"version\":\"1.0\"}",
           temperatureRead(), rele ? "true" : "false", WiFi.RSSI(),
           (unsigned long)cambios);
  return String(s);
}

void ponerRele(bool on) {
  if (on == rele) return;
  rele = on;
  cambios++;
  digitalWrite(PIN_RELE, rele == RELE_ACTIVO_ALTO ? HIGH : LOW);
  hayCambio = true;               // el aviso sale desde loop()
}

// Cabecera «Authorization: Bearer <ficha>»
bool autorizado(AsyncWebServerRequest* r) {
  if (!r->hasHeader("Authorization")) return false;
  return r->header("Authorization") == String("Bearer ") + FICHA_API;
}

void rutas() {
  servidor.on("/api/estado", HTTP_GET, [](AsyncWebServerRequest* r) {
    if (!autorizado(r)) return r->send(401, "text/plain", "ficha");
    r->send(200, "application/json", estado());
  });
  // El cuerpo llega aparte, a trozos: aquí cabe en uno solo
  servidor.on(
      "/api/rele", HTTP_POST,
      [](AsyncWebServerRequest* r) {  // sin cuerpo: 400
        if (!r->contentLength()) r->send(400, "text/plain", "cuerpo");
      },
      nullptr,
      [](AsyncWebServerRequest* r, uint8_t* datos, size_t n,
         size_t inicio, size_t total) {
        if (!autorizado(r)) return r->send(401, "text/plain", "ficha");
        String cuerpo((const char*)datos, n);
        if (cuerpo.indexOf("\"TOGGLE\"") >= 0) ponerRele(!rele);
        else if (cuerpo.indexOf("\"ON\"") >= 0) ponerRele(true);
        else if (cuerpo.indexOf("\"OFF\"") >= 0) ponerRele(false);
        else return r->send(400, "text/plain", "estado: ON|OFF|TOGGLE");
        r->send(200, "application/json", estado());
      });
  servidor.onNotFound([](AsyncWebServerRequest* r) {
    r->send(404, "text/plain", "no existe");
  });
}

// WebSocket: hasta que manda la ficha, el cliente no recibe nada
void eventoWs(AsyncWebSocket* s, AsyncWebSocketClient* c,
              AwsEventType tipo, void* arg, uint8_t* datos,
              size_t n) {
  if (tipo == WS_EVT_CONNECT) {
    c->setCloseClientOnQueueFull(false);
    c->_tempObject = nullptr;     // nullptr = sin autenticar
  } else if (tipo == WS_EVT_DATA) {
    String m((const char*)datos, n);
    if (m.indexOf("\"auth\"") >= 0 && m.indexOf(FICHA_API) >= 0) {
      c->_tempObject = (void*)1;  // autenticado
      c->text(estado());
    } else if (c->_tempObject == nullptr) {
      c->close(4001, "ficha");
    }
  }
}

void avisarClientes() {
  String e = estado();
  for (auto& c : ws.getClients())
    if (c.status() == WS_CONNECTED && c._tempObject != nullptr)
      c.text(e);
}

void setup() {
  Serial.begin(115200);
  gpio_set_level(gpio_num_t(PIN_RELE), !RELE_ACTIVO_ALTO);  // reposo
  pinMode(PIN_RELE, OUTPUT);      // sale ya con el nivel de reposo
  pinMode(PIN_PULSADOR, INPUT_PULLUP);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("placa-api");
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  uint32_t t0 = millis();
  while (!WiFi.isConnected() && millis() - t0 < 20000) delay(100);
  MDNS.begin("placa-api");
  MDNS.addService("http", "tcp", 80);
  rutas();
  ws.onEvent(eventoWs);
  servidor.addHandler(&ws);
  servidor.begin();
  Serial.printf("http://placa-api.local  http://%s\n",
                WiFi.localIP().toString().c_str());
}

void loop() {
  // Pulsador con antirrebote: un flanco de bajada estable conmuta
  static bool antes = HIGH;
  static uint32_t desde = 0;
  bool ahora = digitalRead(PIN_PULSADOR);
  if (ahora != antes && millis() - desde > REBOTE_MS) {
    desde = millis();
    antes = ahora;
    if (ahora == LOW) ponerRele(!rele);
  }
  static uint32_t ultimo = 0;
  if (hayCambio || millis() - ultimo >= PERIODO_WS_MS) {
    hayCambio = false;
    ultimo = millis();
    ws.cleanupClients();
    avisarClientes();
    Serial.println(estado());
  }
}
