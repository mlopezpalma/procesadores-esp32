// Capítulo 30, proyecto 30b — Robot de equilibrio con ajuste en vivo
// desde el navegador. El lazo de 500 Hz es el de 30a (robot.h), en
// el núcleo 1; la WiFi, el servidor web y el WebSocket viven en el
// núcleo 0, donde el núcleo Arduino ya pone la pila de red. La
// página manda órdenes de texto (las de 30a) y recibe la telemetría.
#include <AsyncTCP.h>
#include <ESPAsyncWebServer.h>
#include <WiFi.h>
#include <Wire.h>  // para que PlatformIO la encuentre (robot.h)
#include "pagina.h"
#include "robot.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

AsyncWebServer servidor(80);
AsyncWebSocket ws("/ws");

void orden(const String& l) {  // mismas órdenes que 30a
  const int esp = l.indexOf(' ');
  if (esp < 0) return;
  const String c = l.substring(0, esp);
  const float x = l.substring(esp + 1).toFloat();
  portENTER_CRITICAL(&cerrojo);
  if (c == "kpa") mando.g.kpA = x;
  else if (c == "kda") mando.g.kdA = x;
  else if (c == "kpv") mando.g.kpV = x;
  else if (c == "kiv") mando.g.kiV = x;
  else if (c == "lqr") mando.g.lqr = x != 0;
  else if (c == "v") mando.vRef = x;
  else if (c == "w") mando.wRef = x;
  else if (c == "tau") mando.tau = x;
  portEXIT_CRITICAL(&cerrojo);
}

void alEvento(AsyncWebSocket*, AsyncWebSocketClient*, AwsEventType tipo,
              void* arg, uint8_t* datos, size_t n) {
  if (tipo != WS_EVT_DATA) return;
  const auto* info = static_cast<AwsFrameInfo*>(arg);
  if (info->final && info->index == 0 && info->opcode == WS_TEXT)
    orden(String(reinterpret_cast<const char*>(datos), n));
}

void telemetria(void*) {  // vacía la cola y la manda a la página
  Muestra s;
  char txt[64];
  for (;;) {
    if (xQueueReceive(colaTel, &s, portMAX_DELAY) != pdTRUE) continue;
    ws.cleanupClients();
    if (ws.count() == 0 || !ws.availableForWriteAll()) continue;
    snprintf(txt, sizeof(txt), "%lu,%.2f,%.2f,%.3f,%.2f,%u",
             (unsigned long)s.ms, s.th * RAD_TO_DEG,
             s.thRef * RAD_TO_DEG, s.v, s.u, s.calculoUs);
    ws.textAll(txt);
  }
}

void setup() {
  Serial.begin(115200);
  iniciarHardware();
  arrancarLazo();  // el robot equilibra aunque no haya red
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++)
    delay(250);
  Serial.printf("# abre http://%s\n",
                WiFi.localIP().toString().c_str());
  ws.onEvent(alEvento);
  servidor.addHandler(&ws);
  servidor.on("/", HTTP_GET, [](AsyncWebServerRequest* r) {
    r->send(200, "text/html", PAGINA);
  });
  servidor.begin();
  xTaskCreatePinnedToCore(telemetria, "tel", 4096, nullptr, 3, nullptr,
                          0);
}

void loop() { vTaskDelete(nullptr); }
