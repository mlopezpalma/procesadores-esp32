// Capítulo 65, proyecto 65g — Grabar y reproducir audio en la microSD:
//   g  graba 10 s del INMP441 a 16 kHz en /grabacion.wav
//   w  reproduce /grabacion.wav por el MAX98357
//   m  reproduce /musica.mp3 (cópialo antes a la tarjeta)
// La grabación usa la cadena I2S del libro; la reproducción, la
// biblioteca ESP8266Audio 2.4.3 (decodificadores WAV y MP3).
#include <Arduino.h>
#include <SD.h>
#include <SPI.h>
#include "AudioFileSourceSD.h"
#include "AudioGeneratorMP3.h"
#include "AudioGeneratorWAV.h"
#include "AudioOutputI2S.h"
#include "pines.h"
#include "wav.h"

constexpr uint32_t F_MUESTREO = 16000;   // FS ya es fs::FS de Arduino
constexpr int N = 512;
constexpr int SEGUNDOS = 10;

void grabar() {
  audio::Cadena mic;
  if (!mic.inicia(PINES_MIC, F_MUESTREO, 4, N)) return;
  File f = SD.open("/grabacion.wav", FILE_WRITE);
  cabeceraWav(f, F_MUESTREO, 0);        // provisional
  static float x[N];
  static int16_t m[N];
  uint32_t bytes = 0;
  for (int b = 0; b < SEGUNDOS * (int)F_MUESTREO / N; b++) {
    mic.lee(x, N);
    for (int i = 0; i < N; i++)
      m[i] = (int16_t)lrintf(constrain(x[i] * 8, -1.0f, 1.0f) * 32767);
    bytes += f.write((const uint8_t*)m, sizeof(m));
  }
  cabeceraWav(f, F_MUESTREO, bytes);    // con el tamaño real
  f.close();
  mic.termina();                        // libera el I2S
  Serial.printf("grabados %lu bytes\n", (unsigned long)bytes);
}

void reproducir(const char* ruta, bool mp3) {
  AudioOutputI2S salida;
  salida.SetPinout(PIN_AMP_BCLK, PIN_AMP_WS, PIN_AMP_DIN);
  AudioFileSourceSD fuente(ruta);
  AudioGeneratorWAV wav;
  AudioGeneratorMP3 dec;
  AudioGenerator* g = mp3 ? (AudioGenerator*)&dec : &wav;
  if (!g->begin(&fuente, &salida)) {
    Serial.printf("no puedo abrir %s\n", ruta);
    return;
  }
  while (g->isRunning())
    if (!g->loop()) g->stop();
  Serial.println("fin");
}

void setup() {
  Serial.begin(115200);
  SPI.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  if (!SD.begin(PIN_SD_CS, SPI, 20000000))
    Serial.println("No hay tarjeta SD");
  Serial.println("65g: g graba | w reproduce WAV | m reproduce MP3");
}

void loop() {
  if (!Serial.available()) return;
  switch (Serial.read()) {
    case 'g': grabar(); break;
    case 'w': reproducir("/grabacion.wav", false); break;
    case 'm': reproducir("/musica.mp3", true); break;
  }
}
