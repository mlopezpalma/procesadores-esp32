// Capítulo 4 — Temporizador hardware frente a esp_timer.
// Dos relojes piden «avísame cada 1 ms»:
//  - un temporizador hardware (GPTimer) con timerBegin/timerAlarm, cuya
//    ISR conmuta PIN_ONDA (onda cuadrada de 500 Hz, al osciloscopio);
//  - un esp_timer periódico, cuya función corre en la tarea esp_timer.
// Cada uno anota el periodo real con esp_timer_get_time(). Cada segundo
// se imprime el periodo mínimo y máximo de los dos.
#include <Arduino.h>
#include <esp_timer.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_ONDA = 18;  // salida al osciloscopio
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_ONDA = 18;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_ONDA = 10;
#else  // ESP32-S2, ESP32-S3 y ESP32-C3
constexpr uint8_t PIN_ONDA = 4;
#endif

constexpr uint32_t FREC_TICK_HZ = 1000000;  // 1 tick = 1 us
constexpr uint64_t PERIODO_US = 1000;       // 1 ms

struct Estadistica {      // periodos medidos, en microsegundos
  int64_t anterior = 0;
  int64_t minimo = INT64_MAX;
  int64_t maximo = 0;
  uint32_t cuenta = 0;
};

Estadistica hw, sw;
portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
hw_timer_t *temporizador = nullptr;

inline void anotar(Estadistica &e) {
  const int64_t ahora = esp_timer_get_time();
  if (e.anterior != 0) {
    const int64_t periodo = ahora - e.anterior;
    if (periodo < e.minimo) e.minimo = periodo;
    if (periodo > e.maximo) e.maximo = periodo;
    e.cuenta++;
  }
  e.anterior = ahora;
}

void ARDUINO_ISR_ATTR alarmaHw() {
  static bool nivel = false;
  nivel = !nivel;
  digitalWrite(PIN_ONDA, nivel);
  portENTER_CRITICAL_ISR(&cerrojo);
  anotar(hw);
  portEXIT_CRITICAL_ISR(&cerrojo);
}

void alarmaSw(void *) {  // corre en la tarea esp_timer, no en ISR
  portENTER_CRITICAL(&cerrojo);
  anotar(sw);
  portEXIT_CRITICAL(&cerrojo);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_ONDA, OUTPUT);

  temporizador = timerBegin(FREC_TICK_HZ);         // núcleo 3.x
  timerAttachInterrupt(temporizador, &alarmaHw);
  timerAlarm(temporizador, PERIODO_US, true, 0);   // recarga: sí

  esp_timer_handle_t periodico;
  const esp_timer_create_args_t args = {
      .callback = &alarmaSw, .arg = nullptr,
      .dispatch_method = ESP_TIMER_TASK, .name = "periodico",
      .skip_unhandled_events = false};
  esp_timer_create(&args, &periodico);
  esp_timer_start_periodic(periodico, PERIODO_US);
}

void imprimir(const char *nombre, Estadistica &e) {
  portENTER_CRITICAL(&cerrojo);
  const Estadistica copia = e;
  e.minimo = INT64_MAX;  // se reinicia para el segundo siguiente
  e.maximo = 0;
  e.cuenta = 0;
  portEXIT_CRITICAL(&cerrojo);
  Serial.printf("%-9s %4lu avisos  periodo min %lld us  max %lld us\n",
                nombre, copia.cuenta, copia.minimo, copia.maximo);
}

void loop() {
  delay(1000);
  imprimir("hardware", hw);
  imprimir("esp_timer", sw);
}
