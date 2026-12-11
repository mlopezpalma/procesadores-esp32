// Capítulo 71d — La cámara hace una foto JPEG y la pasarela pregunta
// al modelo qué se ve. Orden por el monitor serie:
//   foto                 describe la imagen
//   foto ¿Hay alguien?   pregunta concreta sobre la imagen
// La imagen viaja en binario a la pasarela (POST /v1/imagen), que la
// pasa a base64 y la manda a la API como bloque «image»
// (platform.claude.com/docs/en/build-with-claude/vision).
#include <Arduino.h>
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <WiFi.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "placa_camara.h"
#include "red.h"

// VGA (640 × 480): bastante detalle y pocos tokens de imagen.
constexpr framesize_t TAMANO = FRAMESIZE_VGA;
constexpr int CALIDAD_JPEG = 12;  // 0-63: menos es más calidad

// Codifica la pregunta para la URL (RFC 3986: lo que no es letra,
// cifra o -._~ va como %XX, también los bytes de la ñ y los acentos).
String paraUrl(const String& s) {
  String r;
  for (uint8_t c : s) {
    if (isalnum(c) || strchr("-._~", c)) {
      r += char(c);
    } else {
      char h[4];
      snprintf(h, sizeof h, "%%%02X", c);
      r += h;
    }
  }
  return r;
}

void fotoYPregunta(const String& pregunta) {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("La cámara no da imagen");
    return;
  }
  Serial.printf("JPEG de %u × %u, %u B\n", fb->width, fb->height,
                fb->len);
  String url = String("http://") + PASARELA_HOST + ":" +
               PASARELA_PUERTO + "/v1/imagen?pregunta=" +
               paraUrl(pregunta);
  HTTPClient http;
  http.setTimeout(60000);
  http.begin(url);
  http.addHeader("Authorization", "Bearer " DISPOSITIVO_TOKEN);
  http.addHeader("Content-Type", "image/jpeg");
  uint32_t t0 = millis();
  int codigo = http.POST(fb->buf, fb->len);
  esp_camera_fb_return(fb);  // el búfer vuelve a la cámara cuanto antes
  String resp = http.getString();
  http.end();
  Serial.printf("HTTP %d en %lu ms\n", codigo,
                (unsigned long)(millis() - t0));
  JsonDocument d;
  if (codigo != 200 || deserializeJson(d, resp)) {
    Serial.println(resp);
    return;
  }
  Serial.println(d["respuesta"].as<const char*>());
  Serial.printf("[%d + %d tokens · %.5f $]\n", d["entrada"] | 0,
                d["salida"] | 0, d["coste_usd"] | 0.0);
}

void setup() {
  Serial.begin(115200);
  if (iniciarCamara(PIXFORMAT_JPEG, TAMANO, 1, CALIDAD_JPEG) != ESP_OK)
    return;
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  Serial.println("Escribe «foto» o «foto <pregunta>»");
}

void loop() {
  bool wifi = red::mantener();
  if (!Serial.available()) return;
  String l = Serial.readStringUntil('\n');
  l.trim();
  if (!l.startsWith("foto")) return;
  if (!wifi) {
    Serial.println("Sin WiFi todavía");
    return;
  }
  String p = l.substring(4);
  p.trim();
  fotoYPregunta(p.length() ? p : "Describe la imagen en dos frases.");
}
