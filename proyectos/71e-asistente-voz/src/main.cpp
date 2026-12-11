// Capítulo 71e — Asistente de voz. Mientras pulsas el botón, la placa
// graba (máximo 3 s, 16 kHz, 16 bits); al soltarlo manda el WAV a la
// pasarela (POST /v1/voz?audio=1), que lo transcribe, pregunta al
// modelo y devuelve la respuesta hablada en otro WAV, que la placa
// pasa al amplificador sin guardarlo entero.
// I2S en dúplex: el INMP441 entra por DIN y el MAX98357 sale por DOUT
// con el mismo reloj (capítulo «I2S, TDM y PDM»). Ranuras de 32
// bits: el micrófono da 24 bits alineados a la izquierda.
#include <Arduino.h>
#include <ESP_I2S.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <llm_libro.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "pines_voz.h"

constexpr uint32_t FS = 16000;
constexpr uint32_t MAX_MUESTRAS = 3 * FS;   // 3 s
constexpr int DESPLAZA = 13;  // 32 → 16 bits con +18 dB de ganancia
I2SClass i2s;
uint8_t* wavbuf = nullptr;   // cabecera de 44 B + muestras
uint32_t n = 0;              // muestras grabadas

// Lee un bloque del micrófono y lo añade como 16 bits con saturación.
void grabarBloque() {
  int32_t crudo[256];
  size_t b = i2s.readBytes((char*)crudo, sizeof crudo);
  int16_t* pcm = (int16_t*)(wavbuf + wav::CABECERA);
  for (size_t i = 0; i < b / 4 && n < MAX_MUESTRAS; i++) {
    int32_t v = crudo[i] >> DESPLAZA;
    pcm[n++] = v > 32767 ? 32767 : v < -32768 ? -32768 : v;
  }
}

// Reproduce el WAV de la respuesta a trozos, según llega.
void reproducir(Stream& s, uint32_t bytes) {
  int16_t in[256];
  int32_t out[256];
  while (bytes > 0) {
    size_t pide = min<uint32_t>(bytes, sizeof in);
    size_t leidos = s.readBytes((char*)in, pide);
    if (leidos == 0) break;           // la conexión se cortó
    for (size_t i = 0; i < leidos / 2; i++)
      out[i] = int32_t(in[i]) << 16;   // 16 bits arriba del todo
    i2s.write((uint8_t*)out, leidos * 2);
    bytes -= leidos;
  }
}

void enviar() {
  wav::escribir(wavbuf, n, FS);
  HTTPClient http;
  http.setTimeout(60000);
  http.begin(String("http://") + PASARELA_HOST + ":" + PASARELA_PUERTO +
             "/v1/voz?audio=1");
  http.addHeader("Authorization", "Bearer " DISPOSITIVO_TOKEN);
  http.addHeader("Content-Type", "audio/wav");
  uint32_t t0 = millis();
  int codigo = http.POST(wavbuf, wav::CABECERA + 2 * n);
  Serial.printf("HTTP %d en %lu ms\n", codigo,
                (unsigned long)(millis() - t0));
  if (codigo != 200) {
    Serial.println(http.getString());  // 422: silencio o no se entiende
    http.end();
    return;
  }
  Stream* s = http.getStreamPtr();
  uint8_t cab[wav::CABECERA];
  wav::Formato f;
  bool hay = s->readBytes(cab, sizeof cab) == sizeof cab;
  if (hay && wav::leer(cab, f) && f.fs == FS) {
    reproducir(*s, f.bytes_datos);
  } else {
    Serial.println("La respuesta no es un WAV de 16 kHz");
  }
  http.end();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_HABLAR, INPUT_PULLUP);
  // Búfer en PSRAM si la hay; si no, en la RAM interna (96 kB).
  size_t tam = wav::CABECERA + 2 * MAX_MUESTRAS;
  wavbuf = (uint8_t*)heap_caps_malloc(tam, MALLOC_CAP_SPIRAM);
  if (!wavbuf)
    wavbuf = (uint8_t*)heap_caps_malloc(tam, MALLOC_CAP_8BIT);
  i2s.setPins(PIN_BCLK, PIN_WS, PIN_DOUT, PIN_DIN);
  if (!wavbuf || !i2s.begin(I2S_MODE_STD, FS, I2S_DATA_BIT_WIDTH_32BIT,
                            I2S_SLOT_MODE_MONO, I2S_STD_SLOT_LEFT)) {
    Serial.println("Sin memoria o sin I2S");
    return;
  }
  WiFi.mode(WIFI_STA);
  if (strlen(WIFI_SSID) == 0) {
    Serial.println("Rellena include/secretos.h");
    return;
  }
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  Serial.printf("Mantén pulsado GPIO%d para hablar\n", PIN_HABLAR);
}

void loop() {
  static bool grabando = false;
  bool pulsado = digitalRead(PIN_HABLAR) == LOW;
  if (pulsado && !grabando && WiFi.status() == WL_CONNECTED) {
    grabando = true;
    n = 0;
    grabarBloque();  // el primer bloque se tira: arranque del micro
    n = 0;
    Serial.println("Grabando...");
  }
  if (grabando && pulsado && n < MAX_MUESTRAS) {
    grabarBloque();
  } else if (grabando) {
    grabando = false;
    Serial.printf("%.2f s grabados\n", n / float(FS));
    if (n > FS / 4) enviar();  // menos de 0,25 s: pulsación sin querer
  }
}
