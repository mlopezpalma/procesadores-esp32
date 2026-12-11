// Capítulo de voz, proyecto 70f — Medidor de ruido que distingue voz.
// Bloques de 512 muestras (32 ms). Un bloque es «voz» si el detector
// con suelo de ruido lo marca Y tiene una frecuencia fundamental entre
// 80 y 400 Hz (autocorrelación, capítulo «Audio en el ESP32»): un
// portazo tiene energía pero no tono; un zumbido tiene tono pero no
// cambia. Cada 10 s publica en libro/<placa>/ruido:
//   {"leq":…, "leq_voz":…, "leq_ruido":…, "voz_pct":…}
// en dB SPL estimados SIN calibrar: dBFS + 120 (INMP441: −26 dBFS
// con 94 dB SPL), sin ponderación A, ±3 dB o más.
#include <Arduino.h>
#include <WiFi.h>
#include <espMqttClient.h>
#include "dsp_libro.h"
#include "pines.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t FS = 16000;
constexpr int N = 512;                 // 32 ms
constexpr float DB_SPL = 120.0f;       // 94 dB SPL − (−26 dBFS)
constexpr uint32_t PERIODO_MS = 10000;

audio::Cadena cadena;
dsp::VadSuelo vad;
espMqttClient mqtt;
float x[N];
double eTotal = 0, eVoz = 0, eRuido = 0;  // Σx² de cada clase
int nTotal = 0, nVoz = 0;
uint32_t ultimo = 0, ultimoIntento = 0;
String tema;

// Nivel equivalente: 10·log10 de la media de x² (un seno de
// amplitud 1 = 0 dBFS, de ahí el +3,01) más el paso a dB SPL. Sin
// bloques de esa clase escribe null, que es JSON válido.
String leq(double suma, int bloques) {
  if (bloques == 0) return "null";
  const double m = suma / ((double)bloques * N) + 1e-20;
  return String(10 * log10(m) + 3.01 + DB_SPL, 1);
}

void setup() {
  Serial.begin(115200);
  vad.umbral = 6.0f;
  if (!cadena.inicia(PINES, FS, 4, N)) Serial.println("Sin I2S");
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  uint8_t mac[6];
  WiFi.macAddress(mac);
  char id[7];
  snprintf(id, sizeof id, "%02x%02x%02x", mac[3], mac[4], mac[5]);
  tema = String("libro/") + id + "/ruido";
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO);
  Serial.printf("70f: publico en %s\n", tema.c_str());
}

void loop() {                          // el ritmo lo marca el I2S
  cadena.lee(x, N);
  double s = 0;
  for (int i = 0; i < N; i++) s += (double)x[i] * x[i];
  const bool actividad = vad.bloque(x, N);
  const float f0 = dsp::tono_autocorrelacion(x, N, FS, 80, 400);
  const bool voz = actividad && f0 > 0;
  eTotal += s;
  nTotal++;
  if (voz) {
    eVoz += s;
    nVoz++;
  } else {
    eRuido += s;
  }
  if (WiFi.status() == WL_CONNECTED && !mqtt.connected() &&
      millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();
  }
  if (millis() - ultimo < PERIODO_MS) return;
  ultimo = millis();
  const String j = "{\"leq\":" + leq(eTotal, nTotal) +
                   ",\"leq_voz\":" + leq(eVoz, nVoz) +
                   ",\"leq_ruido\":" + leq(eRuido, nTotal - nVoz) +
                   ",\"voz_pct\":" + String(nVoz * 100 / nTotal) + "}";
  Serial.println(j);
  if (mqtt.connected()) mqtt.publish(tema.c_str(), 0, false, j.c_str());
  eTotal = eVoz = eRuido = 0;
  nTotal = nVoz = 0;
}
