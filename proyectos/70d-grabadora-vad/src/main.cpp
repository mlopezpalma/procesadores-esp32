// Capítulo de voz, proyecto 70d — Grabadora activada por la voz.
// Cada bloque de 256 muestras (16 ms) pasa por dsp::VadSuelo. En
// reposo, los últimos 0,5 s se guardan en un anillo; cuando aparece
// voz se abre /voz/NNNN.wav, se escribe el anillo (así no se pierde
// el arranque de la frase) y se sigue grabando hasta 1 s de silencio.
#include <Arduino.h>
#include <SD.h>
#include <SPI.h>
#include "dsp_libro.h"
#include "pines.h"
#include "wav.h"

constexpr uint32_t F_MUESTREO = 16000;
constexpr int N = 256;                   // 16 ms por bloque
constexpr int PREVIO = 32;               // bloques del anillo: 0,51 s
constexpr int SILENCIO_FIN = 62;         // bloques: ≈ 1 s
constexpr int MAX_BLOQUES = 60 * F_MUESTREO / N;  // 60 s por archivo
constexpr float GANANCIA = 8.0f;

audio::Cadena mic;
dsp::VadSuelo vad;
float x[N];
int16_t anillo[PREVIO][N];
int cabeza = 0;                          // bloque más antiguo
File archivo;
uint32_t bytes = 0;
int silencio = 0, bloquesArchivo = 0, numero = 0;

void abre() {
  char ruta[20];
  do snprintf(ruta, sizeof ruta, "/voz/%04d.wav", numero++);
  while (SD.exists(ruta));
  archivo = SD.open(ruta, FILE_WRITE);
  cabeceraWav(archivo, F_MUESTREO, 0);   // provisional
  bytes = 0;
  for (int k = 0; k < PREVIO; k++) {     // del más antiguo al último
    const int16_t* b = anillo[(cabeza + k) % PREVIO];
    bytes += archivo.write((const uint8_t*)b, sizeof anillo[0]);
  }
  bloquesArchivo = PREVIO;
  silencio = 0;
  Serial.printf("Voz: grabo %s (suelo %.1f dB)\n", ruta, vad.suelo);
}

void cierra() {
  cabeceraWav(archivo, F_MUESTREO, bytes);
  archivo.close();
  Serial.printf("Fin: %.1f s guardados\n", bytes / 2.0f / F_MUESTREO);
}

void setup() {
  Serial.begin(115200);
  SPI.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  if (!SD.begin(PIN_SD_CS, SPI, 20000000)) Serial.println("Sin SD");
  SD.mkdir("/voz");
  // 8 búferes de DMA (128 ms): margen para las pausas de la SD
  if (!mic.inicia(PINES_MIC, F_MUESTREO, 8, N))
    Serial.println("Sin I2S");
  Serial.println("70d: graba solo cuando hay voz");
}

void loop() {
  mic.lee(x, N);
  int16_t* m = anillo[cabeza];           // pisa el más antiguo
  for (int i = 0; i < N; i++) {
    x[i] = constrain(x[i] * GANANCIA, -1.0f, 1.0f);
    m[i] = (int16_t)lrintf(x[i] * 32767.0f);
  }
  cabeza = (cabeza + 1) % PREVIO;
  const bool voz = vad.bloque(x, N);     // con la retención incluida
  if (!archivo) {
    if (voz) abre();
    return;
  }
  bytes += archivo.write((const uint8_t*)m, sizeof anillo[0]);
  silencio = voz ? 0 : silencio + 1;
  if (silencio >= SILENCIO_FIN || ++bloquesArchivo >= MAX_BLOQUES)
    cierra();
}
