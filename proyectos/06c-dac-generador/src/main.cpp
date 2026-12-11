// Capítulo 6 — Generador de onda con el DAC (solo ESP32 y ESP32-S2).
// Canal 0: seno de 100 Hz hecho por programa. Un temporizador hardware
//   dispara 10 000 veces por segundo y la ISR escribe la muestra
//   siguiente de una tabla de 100 puntos.
// Canal 1: coseno de 1 kHz hecho por el generador de coseno del chip,
//   sin gastar CPU.
#include <Arduino.h>
#include <math.h>
#include <driver/dac_oneshot.h>
#include <driver/dac_cosine.h>
#include <hal/dac_ll.h>

#if CONFIG_IDF_TARGET_ESP32
// DAC canal 0 = GPIO25 y canal 1 = GPIO26 (soc/dac_channel.h)
#elif CONFIG_IDF_TARGET_ESP32S2
// DAC canal 0 = GPIO17 y canal 1 = GPIO18 (soc/dac_channel.h)
#endif

constexpr int PUNTOS = 100;               // muestras por periodo
constexpr uint32_t FREC_MUESTREO = 10000; // Hz -> 10 kHz / 100 = 100 Hz
constexpr uint32_t FREC_COSENO = 1000;    // Hz, generador del chip

uint8_t tabla[PUNTOS];
volatile int posicion = 0;

void ARDUINO_ISR_ATTR siguienteMuestra() {
  // Escritura directa en el registro: rápida y segura dentro de la ISR
  dac_ll_update_output_value(DAC_CHAN_0, tabla[posicion]);
  posicion = (posicion + 1) % PUNTOS;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  for (int i = 0; i < PUNTOS; i++) {       // seno entre 0 y 255
    tabla[i] = lroundf(127.5f + 127.5f * sinf(2 * PI * i / PUNTOS));
  }

  dac_oneshot_handle_t canal0;              // enciende el canal 0
  dac_oneshot_config_t c0 = {.chan_id = DAC_CHAN_0};
  ESP_ERROR_CHECK(dac_oneshot_new_channel(&c0, &canal0));

  dac_cosine_handle_t canal1;
  dac_cosine_config_t c1 = {};
  c1.chan_id = DAC_CHAN_1;
  c1.freq_hz = FREC_COSENO;
  c1.clk_src = DAC_COSINE_CLK_SRC_DEFAULT;
  c1.atten = DAC_COSINE_ATTEN_DEFAULT;     // amplitud completa
  c1.phase = DAC_COSINE_PHASE_0;
  c1.offset = 0;
  ESP_ERROR_CHECK(dac_cosine_new_channel(&c1, &canal1));
  ESP_ERROR_CHECK(dac_cosine_start(canal1));

  hw_timer_t *t = timerBegin(1000000);     // tick de 1 us
  timerAttachInterrupt(t, &siguienteMuestra);
  timerAlarm(t, 1000000 / FREC_MUESTREO, true, 0);
  Serial.printf("Seno de %lu Hz en el canal 0, coseno de %lu Hz"
                " en el canal 1\n", FREC_MUESTREO / PUNTOS,
                FREC_COSENO);
}

void loop() {
  delay(1000);  // todo ocurre en la ISR y en el hardware
}
