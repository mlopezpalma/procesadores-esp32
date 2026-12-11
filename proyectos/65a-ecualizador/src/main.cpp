// Capítulo 65, proyecto 65a — Cadena de audio en tiempo real con
// ecualizador gráfico de 10 bandas: INMP441 -> paso alto de 80 Hz ->
// notch de 50 Hz (opcional) -> 10 biquads peaking -> MAX98357.
// El audio corre en el núcleo 1, en bloques de 128 muestras a 48 kHz;
// una tarea en el núcleo 0 atiende el monitor serie y calcula los
// coeficientes nuevos, que pasan al audio por una cola. Órdenes:
//   g <banda 0-9> <dB>   ganancia de una banda (±12 dB)
//   n                    notch de 50 Hz sí/no
//   v <dB>               volumen de salida
#include <Arduino.h>
#include "coef_audio.h"
#include "dsp_libro.h"
#include "pines_audio.h"

constexpr uint32_t FS = 48000;
constexpr int BLOQUE = 128;            // 2,67 ms
constexpr int BUFS = 3, TRAMAS = 128;  // anillo de DMA por sentido
constexpr int BANDAS = 10;
constexpr float Q_OCTAVA = 1.4142f;    // ancho de una octava

struct Cambio { int banda; float c[5]; };   // banda −1: volumen
QueueHandle_t cambios;
audio::Cadena cadena;
volatile float cargaPct = 0;           // CPU del bloque / su duración
volatile bool conNotch = false;
volatile float volumen = 1.0f;

void tareaAudio(void*) {
  static float x[BLOQUE];
  dsp::SosF32<1> pasoAlto, notch;
  dsp::SosF32<BANDAS> eq;
  pasoAlto.inicia(SOS_PASO_ALTO_F32, 1);
  notch.inicia(SOS_ZUMBIDO_F32, 1);
  static float plano[BANDAS][5];        // todas a 0 dB: b = a
  for (int k = 0; k < BANDAS; k++)
    dsp::cookbook(4, 1000.0f * powf(2, k - 5), FS, Q_OCTAVA, 0,
                  plano[k]);
  eq.inicia(plano, BANDAS);
  const float durUs = 1e6f * BLOQUE / FS;
  while (true) {
    cadena.lee(x, BLOQUE);
    const uint32_t t0 = micros();
    Cambio c;                           // aplica cambios entre bloques
    while (xQueueReceive(cambios, &c, 0) == pdTRUE)
      eq.seccion(c.banda).coeficientes(c.c);
    for (int i = 0; i < BLOQUE; i++) {
      float v = pasoAlto.paso(x[i]);
      if (conNotch) v = notch.paso(v);
      x[i] = dsp::recorte_suave(volumen * eq.paso(v));
    }
    cargaPct = 100.0f * (micros() - t0) / durUs;
    cadena.escribe(x, BLOQUE);
  }
}

void ordenes() {                        // una orden del monitor
  const char orden = Serial.read();
  if (orden == 'g') {
    Cambio c;
    c.banda = Serial.parseInt();
    const float db = constrain(Serial.parseFloat(), -12.0f, 12.0f);
    if (c.banda < 0 || c.banda >= BANDAS) return;
    dsp::cookbook(4, 1000.0f * powf(2, c.banda - 5), FS, Q_OCTAVA, db,
                  c.c);
    xQueueSend(cambios, &c, 0);
    Serial.printf("banda %d (%.0f Hz): %+.1f dB\n", c.banda,
                  1000.0f * powf(2, c.banda - 5), db);
  } else if (orden == 'n') {
    conNotch = !conNotch;
  } else if (orden == 'v') {
    volumen = powf(10.0f, Serial.parseFloat() / 20.0f);
  }
}

void tareaInterfaz(void*) {             // núcleo 0
  uint32_t t = 0;
  while (true) {
    if (millis() - t > 2000) {
      t = millis();
      Serial.printf("carga del audio: %.1f %%, notch %s\n", cargaPct,
                    conNotch ? "si" : "no");
    }
    if (Serial.available()) ordenes();
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  if (!cadena.inicia(PINES, FS, BUFS, TRAMAS)) {
    Serial.println("No arranca el I2S");
    while (true) delay(1000);
  }
  cambios = xQueueCreate(16, sizeof(Cambio));
  xTaskCreatePinnedToCore(tareaAudio, "audio", 6144, nullptr,
                          configMAX_PRIORITIES - 2, nullptr, 1);
  xTaskCreatePinnedToCore(tareaInterfaz, "interfaz", 4096, nullptr, 1,
                          nullptr, 0);
  Serial.printf("65a: %lu Hz, bloque %d, DMA %d x %d. Ordenes: "
                "g banda dB | n | v dB\n", (unsigned long)FS, BLOQUE,
                BUFS, TRAMAS);
}

void loop() { vTaskDelay(portMAX_DELAY); }   // todo va en las tareas
