// Capítulo 71a — Pregunta a la API de Claude desde la placa, por
// HTTPS y sin intermediarios. Escribe una pregunta en el monitor
// serie y la placa imprime la respuesta, los tokens, el tiempo, el
// tamaño de la respuesta y la memoria libre.
// SOLO PARA EL BANCO DE PRUEBAS: la clave está en la flash. Un aparato
// que se entrega a otros habla con la pasarela (71c), no con la API.
// Formato: POST /v1/messages con Authorization: Bearer,
// anthropic-version y content-type
// (https://platform.claude.com/docs/en/api/overview).
#include <Arduino.h>
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <NetworkClientSecure.h>
#include <WiFi.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "raiz_gts_r4.h"

constexpr char URL[] = "https://api.anthropic.com/v1/messages";
constexpr char MODELO[] = "claude-sonnet-5-5";
constexpr char VERSION_API[] = "2026-10-21";
constexpr int MAX_TOKENS = 300;
constexpr bool USAR_PAQUETE_CA = false;  // true: raíces del núcleo

// Cuerpo de la petición: modelo, límite de salida, sistema y pregunta.
String cuerpo(const char* pregunta) {
  JsonDocument d;
  d["model"] = MODELO;
  d["max_tokens"] = MAX_TOKENS;
  d["system"] = "Contesta en español, sin formato y en menos de "
                "60 palabras.";
  d["output_config"]["effort"] = "low";  // menos tokens, más rápido
  JsonObject m = d["messages"].add<JsonObject>();
  m["role"] = "user";
  m["content"] = pregunta;
  String s;
  serializeJson(d, s);
  return s;
}

// Imprime los bloques de texto (puede haber bloques de otro tipo,
// como «thinking», que se saltan) y el uso de tokens.
void mostrar(const String& json) {
  JsonDocument filtro;  // solo se guarda lo que se va a usar
  filtro["content"][0]["type"] = true;
  filtro["content"][0]["text"] = true;
  filtro["stop_reason"] = true;
  filtro["usage"] = true;
  JsonDocument r;
  DeserializationError e =
      deserializeJson(r, json, DeserializationOption::Filter(filtro));
  if (e) {
    Serial.printf("JSON no válido: %s\n", e.c_str());
    return;
  }
  for (JsonObject b : r["content"].as<JsonArray>()) {
    if (b["type"] == "text")
      Serial.println(b["text"].as<const char*>());
  }
  Serial.printf("[parada: %s · entrada %d · salida %d tokens]\n",
                r["stop_reason"] | "?",
                r["usage"]["input_tokens"] | 0,
                r["usage"]["output_tokens"] | 0);
}

void preguntar(const char* pregunta) {
  NetworkClientSecure tls;
  if (USAR_PAQUETE_CA) {
    tls.useBuiltinCACertBundle();
  } else {
    tls.setCACert(RAIZ_GTS_R4);  // nada de setInsecure()
  }
  HTTPClient http;
  http.setTimeout(60000);  // el modelo puede tardar varios segundos
  if (!http.begin(tls, URL)) {
    Serial.println("No se pudo preparar la conexión");
    return;
  }
  http.addHeader("Authorization", "Bearer " ANTHROPIC_CLAVE);
  http.addHeader("anthropic-version", VERSION_API);
  http.addHeader("content-type", "application/json");
  uint32_t libre0 = ESP.getFreeHeap(), t0 = millis();
  int codigo = http.POST(cuerpo(pregunta));
  String resp = http.getString();  // deshace «chunked» si lo hay
  uint32_t ms = millis() - t0;
  Serial.printf("HTTP %d en %lu ms · respuesta %u B · montón "
                "%lu → mín. %lu B\n", codigo, (unsigned long)ms,
                resp.length(), (unsigned long)libre0,
                (unsigned long)ESP.getMinFreeHeap());
  if (codigo == 200) {
    mostrar(resp);
  } else {  // 401 clave, 429 límite, 529 saturada...
    Serial.println(resp.substring(0, 300));
  }
  http.end();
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
  static char linea[200];
  static size_t n = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n' && n < sizeof(linea) - 1) {
      linea[n++] = c;
      continue;
    }
    linea[n] = '\0';
    n = 0;
    if (linea[0] == '\0') continue;
    if (WiFi.status() != WL_CONNECTED) {
      Serial.println("Sin WiFi todavía");
      continue;
    }
    preguntar(linea);
  }
}
