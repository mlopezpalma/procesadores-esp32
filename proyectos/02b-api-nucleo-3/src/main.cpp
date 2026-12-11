// Capítulo 2 — Tres periféricos con la API del núcleo 3.x.
// Un temporizador hardware avisa cada 500 ms; en cada aviso se lee
// el ADC en milivoltios y se pone el brillo del LED (LEDC) en
// proporción a la tensión leída.
#include <Arduino.h>

// Pines: LED en un GPIO libre y entrada analógica en un canal ADC1
#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_LED = 4;
constexpr uint8_t PIN_ADC = 34;  // solo entrada, ADC1
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_LED = 2;
constexpr uint8_t PIN_ADC = 1;
#else  // S2, S3, C3 y H2
constexpr uint8_t PIN_LED = 4;
constexpr uint8_t PIN_ADC = 1;
#endif

constexpr uint32_t FREC_TIMER = 1000000;  // 1 MHz: 1 tic = 1 µs
constexpr uint64_t ALARMA = 500000;       // tics: 500 ms
constexpr uint32_t FREC_PWM = 5000;       // Hz
constexpr uint8_t BITS_PWM = 12;          // 0…4095
constexpr uint32_t MV_MAX = 3300;         // tope de la escala

hw_timer_t *temporizador = nullptr;
volatile uint32_t avisos = 0;  // lo escribe la interrupción

// Rutina de interrupción: corta, en IRAM y sin Serial
void IRAM_ATTR alAvisar() {
  avisos = avisos + 1;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  if (digitalPinToAnalogChannel(PIN_ADC) < 0) {
    Serial.printf("GPIO%u no tiene ADC en este chip\n", PIN_ADC);
  }
  analogReadResolution(12);
  ledcAttach(PIN_LED, FREC_PWM, BITS_PWM);  // 2.x: Setup + AttachPin

  temporizador = timerBegin(FREC_TIMER);          // 2.x: (n, div, sube)
  timerAttachInterrupt(temporizador, &alAvisar);  // 2.x: con flanco
  timerAlarm(temporizador, ALARMA, true, 0);  // 2.x: Write + Enable
}

void loop() {
  static uint32_t vistos = 0;
  if (avisos == vistos) {
    return;  // aún no ha llegado otro aviso
  }
  vistos = avisos;
  const uint32_t mv = analogReadMilliVolts(PIN_ADC);  // calibrado
  const uint32_t duty =
      min(mv, MV_MAX) * ((1u << BITS_PWM) - 1) / MV_MAX;
  ledcWrite(PIN_LED, duty);
  Serial.printf("aviso %lu  t=%llu µs  ADC=%lu mV  duty=%lu\n",
                (unsigned long)vistos, timerReadMicros(temporizador),
                (unsigned long)mv, (unsigned long)duty);
}
