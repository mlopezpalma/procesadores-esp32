// Capítulo 65, proyecto 65b — Efectos y dinámica en tiempo real:
// puerta de ruido, compresor o control automático de ganancia,
// distorsión con recorte suave, trémolo, eco con búfer circular (en
// PSRAM si la placa la tiene) y reverberación de Schroeder. El audio
// va en el núcleo 1 y las órdenes del monitor serie en el 0:
//   p puerta  c compresor  a CAG  d distorsión  t trémolo
//   e eco     r reverberación     (cada letra activa o desactiva)
#include <Arduino.h>
#include "dsp_libro.h"
#include "pines_audio.h"

constexpr uint32_t FS = 48000;
constexpr int BLOQUE = 128, BUFS = 3, TRAMAS = 128;
constexpr float ECO_S = 0.35f;              // retardo del eco
// Schroeder: 4 peines de 29,7 a 43,7 ms y 2 pasa todo de 5 y 1,7 ms
constexpr int RETARDOS[6] = {1427, 1783, 1973, 2099, 241, 83};

audio::Cadena cadena;
dsp::Puerta puerta;
dsp::Compresor comp;
dsp::CAG cag;
dsp::Tremolo trem;
dsp::Eco eco;
dsp::Schroeder rev;
volatile bool activo[7];                    // p c a d t e r
const char LETRAS[] = "pcadter";
volatile float cargaPct = 0;

// Memoria para las líneas de retardo: PSRAM si hay; si no, interna
float* reserva(size_t n) {
  void* p = heap_caps_malloc(n * sizeof(float), MALLOC_CAP_SPIRAM);
  if (!p) p = heap_caps_malloc(n * sizeof(float), MALLOC_CAP_8BIT);
  return (float*)p;
}

void tareaAudio(void*) {
  static float x[BLOQUE];
  const float durUs = 1e6f * BLOQUE / FS;
  while (true) {
    cadena.lee(x, BLOQUE);
    const uint32_t t0 = micros();
    if (activo[2]) cag.bloque(x, BLOQUE);   // por bloques
    for (int i = 0; i < BLOQUE; i++) {
      float v = x[i];
      if (activo[0]) v = puerta.paso(v);
      if (activo[1]) v = comp.paso(v);
      if (activo[3]) v = dsp::recorte_suave(8.0f * v);  // +18 dB
      if (activo[4]) v = trem.paso(v);
      if (activo[5]) v = eco.paso(v);
      if (activo[6]) v = rev.paso(v);
      x[i] = dsp::recorte_suave(v);
    }
    cargaPct = 100.0f * (micros() - t0) / durUs;
    cadena.escribe(x, BLOQUE);
  }
}

void tareaInterfaz(void*) {                 // núcleo 0
  uint32_t t = 0;
  while (true) {
    if (Serial.available()) {
      const char* p = strchr(LETRAS, Serial.read());
      if (p) activo[p - LETRAS] = !activo[p - LETRAS];
    }
    if (millis() - t > 2000) {
      t = millis();
      Serial.printf("carga %.1f %% | ", cargaPct);
      for (int k = 0; k < 7; k++)
        Serial.printf("%c%s ", LETRAS[k], activo[k] ? "+" : "-");
      Serial.printf("| comp %.1f dB\n", comp.ganancia_actual_db());
    }
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  puerta.tiempos(0.001f, 0.2f, FS);         // abre en 1 ms
  comp.T = -30; comp.R = 4; comp.W = 6; comp.ganancia_db = 12;
  comp.tiempos(0.005f, 0.2f, FS);           // ataque 5 ms
  trem.frecuencia(5.0f, FS);
  trem.profundidad = 0.6f;
  const int nEco = (int)(ECO_S * FS);
  int total = 0;
  for (int d : RETARDOS) total += d;
  float* m = reserva(nEco);
  float* mr = reserva(total);
  if (!m || !mr || !cadena.inicia(PINES, FS, BUFS, TRAMAS)) {
    Serial.println("Falta memoria o no arranca el I2S");
    while (true) delay(1000);
  }
  eco.linea.inicia(m, nEco);
  rev.inicia(mr, RETARDOS, 1.5f, FS);       // T60 = 1,5 s
  Serial.printf("65b: PSRAM %s, eco de %d muestras\n",
                psramFound() ? "si" : "no", nEco);
  xTaskCreatePinnedToCore(tareaAudio, "audio", 6144, nullptr,
                          configMAX_PRIORITIES - 2, nullptr, 1);
  xTaskCreatePinnedToCore(tareaInterfaz, "interfaz", 4096, nullptr, 1,
                          nullptr, 0);
}

void loop() { vTaskDelay(portMAX_DELAY); }
