// Capítulo 71b — La respuesta de la API en flujo: eventos SSE que
// llegan mientras el modelo escribe. La placa imprime cada trozo de
// texto según llega y mide el tiempo hasta el primero.
// SOLO PARA EL BANCO DE PRUEBAS, como 71a: la clave está en la flash.
// La petición se escribe a mano sobre TLS para leer el cuerpo byte a
// byte: Fragmentado quita el «chunked» y LectorSse junta los eventos
// (repo/lib/llm_libro). Eventos: message_start, content_block_start,
// ping, content_block_delta, content_block_stop, message_delta y
// message_stop (platform.claude.com/docs/en/build-with-claude/
// streaming).
#include <Arduino.h>
#include <ArduinoJson.h>
#include <NetworkClientSecure.h>
#include <WiFi.h>
#include <llm_libro.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "raiz_gts_r4.h"

constexpr char HOST[] = "api.anthropic.com";
constexpr char MODELO[] = "claude-sonnet-5-5";
constexpr char VERSION_API[] = "2026-10-21";
constexpr uint32_t SILENCIO_MAX_MS = 20000;  // sin bytes: se corta

sse::LectorSse<1024> lector;  // global: 2 kB fuera de la pila

struct Cuenta {
  uint32_t t0, primero, trozos;
  int entrada, salida;
  bool error;
};

String cuerpo(const char* pregunta) {
  JsonDocument d;
  d["model"] = MODELO;
  d["max_tokens"] = 400;
  d["stream"] = true;  // la diferencia con 71a
  d["system"] = "Contesta en español y sin formato.";
  d["output_config"]["effort"] = "low";
  JsonObject m = d["messages"].add<JsonObject>();
  m["role"] = "user";
  m["content"] = pregunta;
  String s;
  serializeJson(d, s);
  return s;
}

// Un evento completo: se mira su nombre y, si hace falta, su JSON.
void atender(Cuenta& k) {
  const char* ev = lector.evento();
  if (lector.truncado()) {
    Serial.printf("\n[evento %s demasiado largo]\n", ev);
    return;
  }
  if (!strcmp(ev, "ping") || !strcmp(ev, "content_block_stop")) return;
  JsonDocument d;
  if (deserializeJson(d, lector.datos())) return;
  if (!strcmp(ev, "content_block_delta") &&
      d["delta"]["type"] == "text_delta") {
    if (k.trozos++ == 0) k.primero = millis() - k.t0;
    Serial.print(d["delta"]["text"].as<const char*>());
  } else if (!strcmp(ev, "message_start")) {
    k.entrada = d["message"]["usage"]["input_tokens"] | 0;
  } else if (!strcmp(ev, "message_delta")) {
    k.salida = d["usage"]["output_tokens"] | 0;  // acumulado
  } else if (!strcmp(ev, "error")) {
    k.error = true;
    Serial.printf("\n[error: %s]\n",
                  d["error"]["type"].as<const char*>());
  }
}

// Lee la línea de estado y las cabeceras. Devuelve el código HTTP.
int cabeceras(NetworkClientSecure& tls, bool& chunked) {
  String l = tls.readStringUntil('\n');  // «HTTP/1.1 200 OK»
  int codigo = l.substring(9, 12).toInt();
  chunked = false;
  while (tls.connected()) {
    l = tls.readStringUntil('\n');
    l.trim();
    if (l.isEmpty()) break;  // fin de las cabeceras
    l.toLowerCase();
    if (l.startsWith("transfer-encoding:") && l.indexOf("chunked") > 0)
      chunked = true;
  }
  return codigo;
}

void preguntar(const char* pregunta) {
  NetworkClientSecure tls;
  tls.setCACert(RAIZ_GTS_R4);
  tls.setTimeout(SILENCIO_MAX_MS / 1000);  // para readStringUntil
  Cuenta k = {millis(), 0, 0, 0, 0, false};
  if (!tls.connect(HOST, 443)) {
    Serial.println("Sin conexión TLS (¿hora? ¿certificado?)");
    return;
  }
  String c = cuerpo(pregunta);
  tls.printf("POST /v1/messages HTTP/1.1\r\nHost: %s\r\n"
             "Authorization: Bearer %s\r\nanthropic-version: %s\r\n"
             "content-type: application/json\r\n"
             "content-length: %u\r\nconnection: close\r\n\r\n",
             HOST, ANTHROPIC_CLAVE, VERSION_API, c.length());
  tls.print(c);
  bool chunked;
  int codigo = cabeceras(tls, chunked);
  Serial.printf("HTTP %d%s\n", codigo, chunked ? " (chunked)" : "");
  sse::Fragmentado frag;
  lector.siguiente();
  uint8_t buf[256];
  uint32_t ultimo = millis();
  size_t bytes = 0;
  while (tls.connected() || tls.available()) {
    int n = tls.read(buf, sizeof buf);
    if (n <= 0) {
      if (millis() - ultimo > SILENCIO_MAX_MS) break;
      delay(1);  // cede la CPU a la pila de red
      continue;
    }
    ultimo = millis();
    bytes += n;
    for (int i = 0; i < n; i++) {
      uint8_t d = buf[i];
      if (chunked && !frag.meter(buf[i], d)) continue;
      if (codigo != 200) {
        Serial.write(d);  // el error llega en JSON, sin eventos
      } else if (lector.meter(char(d))) {
        atender(k);
        lector.siguiente();
      }
    }
    if (chunked && frag.terminado()) break;
  }
  tls.stop();
  Serial.printf("\n[primer trozo a %lu ms · %lu trozos · %u B · "
                "total %lu ms · entrada %d · salida %d]\n",
                (unsigned long)k.primero, (unsigned long)k.trozos,
                bytes, (unsigned long)(millis() - k.t0), k.entrada,
                k.salida);
}

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  if (strlen(WIFI_SSID) == 0 || strlen(ANTHROPIC_CLAVE) == 0) {
    Serial.println("Rellena include/secretos.h (WiFi y clave)");
    return;
  }
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  Serial.println("Escribe una pregunta y pulsa Intro");
}

void loop() {
  static String linea;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n') {
      if (linea.length() < 200) linea += c;
      continue;
    }
    if (linea.length() && WiFi.status() == WL_CONNECTED)
      preguntar(linea.c_str());
    linea = "";
  }
}
