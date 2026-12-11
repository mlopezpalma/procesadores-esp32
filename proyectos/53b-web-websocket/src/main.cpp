// Capítulo 53b — Servidor web y WebSocket por Ethernet.
// La página de "/" abre un WebSocket en /ws; la placa empuja cada
// segundo un JSON con su estado (tiempo encendido, enlace, clientes y
// la latencia de ida y vuelta que mide el navegador) y contesta a los
// "ping" del navegador con un "pong". Servidor asíncrono de ESP32Async:
// el mismo código funciona por WiFi (capítulo 41).
#include <Arduino.h>
#include <ESPAsyncWebServer.h>
#include <ESPmDNS.h>
#include <ETH.h>

#ifndef ETH_PHY_TYPE
#error "La variante de la placa no define el PHY (ETH_PHY_TYPE)"
#endif

constexpr uint16_t PUERTO_WEB = 80;
AsyncWebServer servidor(PUERTO_WEB);
AsyncWebSocket ws("/ws");
volatile bool conIP = false, nuevaIP = false;

const char PAGINA[] PROGMEM = R"HTML(<!doctype html><meta charset=utf-8>
<title>ESP32 por cable</title><h1>ESP32 por cable</h1>
<pre id=e>conectando…</pre><p>Ida y vuelta: <b id=r>–</b> ms</p>
<script>
const s = new WebSocket(`ws://${location.host}/ws`); let t0 = 0;
s.onmessage = m => {
  if (m.data === 'pong') { r.textContent = (performance.now() - t0)
    .toFixed(1); return; }
  e.textContent = JSON.stringify(JSON.parse(m.data), null, 1); };
setInterval(() => { if (s.readyState === 1) {
  t0 = performance.now(); s.send('ping'); } }, 2000);
</script>)HTML";

void alEvento(arduino_event_id_t ev, arduino_event_info_t) {
  if (ev == ARDUINO_EVENT_ETH_START) ETH.setHostname("esp-cable");
  if (ev == ARDUINO_EVENT_ETH_GOT_IP) conIP = nuevaIP = true;
  if (ev == ARDUINO_EVENT_ETH_DISCONNECTED) conIP = false;
}

void alWs(AsyncWebSocket*, AsyncWebSocketClient* c, AwsEventType tipo,
          void* arg, uint8_t* datos, size_t n) {
  if (tipo == WS_EVT_CONNECT) {
    Serial.printf("WS: cliente %u desde %s\n", c->id(),
                  c->remoteIP().toString().c_str());
  } else if (tipo == WS_EVT_DATA) {
    auto* info = static_cast<AwsFrameInfo*>(arg);
    if (info->final && info->opcode == WS_TEXT && n == 4 &&
        memcmp(datos, "ping", 4) == 0)
      c->text("pong");                   // eco inmediato: mide el RTT
  }
}

void setup() {
  Serial.begin(115200);
  Network.onEvent(alEvento);
  ETH.begin();
  ws.onEvent(alWs);
  servidor.addHandler(&ws);
  servidor.on("/", HTTP_GET, [](AsyncWebServerRequest* r) {
    r->send(200, "text/html", PAGINA);
  });
}

void loop() {
  static uint32_t ultimo = 0;
  static bool enMarcha = false;         // servidor y mDNS, una vez
  if (nuevaIP) {                        // el servidor, tras tener IP
    nuevaIP = false;
    if (!enMarcha) {                    // si vuelve el cable, ya está
      servidor.begin();
      MDNS.begin("esp-cable");
      MDNS.addService("http", "tcp", PUERTO_WEB);
      enMarcha = true;
    }
    Serial.printf("Abre http://%s/ o http://esp-cable.local/\n",
                  ETH.localIP().toString().c_str());
  }
  if (conIP && millis() - ultimo >= 1000) {
    ultimo = millis();
    char j[128];
    snprintf(j, sizeof j,
             "{\"s\":%lu,\"mbps\":%u,\"duplex\":%d,\"clientes\":%u}",
             (unsigned long)(millis() / 1000), ETH.linkSpeed(),
             ETH.fullDuplex(), (unsigned)ws.count());
    ws.textAll(j);
    ws.cleanupClients();                 // libera los que se fueron
  }
}
