// Capítulo de voz, proyecto 70g — Órdenes en español con Whisper en
// el PC. La placa escucha siempre con dsp::VadSuelo; cuando hay voz,
// guarda la frase (con 0,32 s de audio anterior) hasta 0,5 s de
// silencio o 3 s, la manda en WAV por HTTP a la pasarela y aplica la
// orden que vuelve: {"texto": …, "orden": "luz", "valor": 0…100}.
// El audio solo viaja dentro de tu red y la pasarela no lo guarda.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include "dsp_libro.h"
#include "pines.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t FS = 16000;
constexpr int N = 256;                   // 16 ms
constexpr int PREVIO = 20;               // bloques: 0,32 s
constexpr int SILENCIO_FIN = 31;         // bloques: ≈ 0,5 s
constexpr int MAX_MUESTRAS = 3 * FS;     // 3 s = 96 kB
constexpr float GANANCIA = 8.0f;
constexpr uint32_t PWM_HZ = 5000;
constexpr uint8_t PWM_BITS = 10;

audio::Cadena mic;
dsp::VadSuelo vad;
float x[N];
int16_t anillo[PREVIO][N];
int cabeza = 0, silencio = 0;
uint8_t* wav = nullptr;                  // 44 bytes de cabecera + PCM
int16_t* pcm = nullptr;
int muestras = -1;                       // −1: no se está grabando

void cabecera(uint32_t datos) {          // RIFF/WAVE PCM 16 bits mono
  const uint32_t v[] = {0x46464952, 36 + datos, 0x45564157, 0x20746d66,
                        16, 0x00010001, FS, FS * 2, 0x00100002,
                        0x61746164, datos};
  memcpy(wav, v, sizeof v);              // little endian, como el chip
}

void enviar() {
  const uint32_t datos = muestras * 2;
  cabecera(datos);
  HTTPClient http;
  http.begin(String("http://") + PASARELA_HOST + ":" +
             PASARELA_PUERTO + "/v1/escucha");
  http.addHeader("Content-Type", "audio/wav");
  http.addHeader("Authorization",
                 String("Bearer ") + DISPOSITIVO_TOKEN);
  http.setTimeout(15000);                // Whisper en CPU tarda
  const uint32_t t0 = millis();
  const int codigo = http.POST(wav, 44 + datos);
  Serial.printf("%.2f s enviados: HTTP %d en %lu ms\n",
                muestras / (float)FS, codigo,
                (unsigned long)(millis() - t0));
  if (codigo == 200) {
    JsonDocument r;
    if (!deserializeJson(r, http.getString())) {
      Serial.printf("Oído: «%s»\n", r["texto"] | "");
      if (r["orden"] == "luz") {
        const int valor = constrain(r["valor"].as<int>(), 0, 100);
        ledcWrite(PIN_LUZ, valor * ((1 << PWM_BITS) - 1) / 100);
        Serial.printf("Lámpara al %d %%\n", valor);
      }
    }
  }
  http.end();
  muestras = -1;
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_LUZ, PWM_HZ, PWM_BITS);
  wav = (uint8_t*)malloc(44 + MAX_MUESTRAS * 2);
  if (!wav) Serial.println("No hay 96 kB libres");
  pcm = (int16_t*)(wav + 44);
  if (!mic.inicia(PINES, FS, 4, N)) Serial.println("Sin I2S");
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  Serial.println("70g: di «enciende la luz» o «pon la luz al 30 %»");
}

void loop() {                            // el ritmo lo marca el I2S
  mic.lee(x, N);
  int16_t* b = anillo[cabeza];
  for (int i = 0; i < N; i++) {
    x[i] = constrain(x[i] * GANANCIA, -1.0f, 1.0f);
    b[i] = (int16_t)lrintf(x[i] * 32767.0f);
  }
  cabeza = (cabeza + 1) % PREVIO;
  const bool voz = vad.bloque(x, N);
  if (!wav || WiFi.status() != WL_CONNECTED) return;
  if (muestras < 0) {                    // en reposo
    if (!voz) return;
    muestras = 0;                        // empieza con el anillo
    for (int k = 0; k < PREVIO; k++, muestras += N)
      memcpy(pcm + muestras, anillo[(cabeza + k) % PREVIO], N * 2);
    silencio = 0;
    return;
  }
  memcpy(pcm + muestras, b, N * 2);
  muestras += N;
  silencio = voz ? 0 : silencio + 1;
  if (silencio >= SILENCIO_FIN || muestras + N > MAX_MUESTRAS) enviar();
}
