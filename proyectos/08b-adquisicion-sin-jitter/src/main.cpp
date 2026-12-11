// Capítulo 8, caso 2 — Adquisición a 10 kHz sin jitter.
// Un temporizador hardware despierta cada 100 µs a la tarea de
// muestreo, que apunta la hora con esp_timer_get_time() y lee un
// pin. Mientras, el núcleo 0 mueve el WiFi. Se compara el jitter con
// la tarea fijada al núcleo 0, sin afinidad y fijada al núcleo 1.
#include <Arduino.h>
#include <esp_timer.h>
#include "carga_red.h"

constexpr int NUCLEOS = portNUM_PROCESSORS;
constexpr uint32_t PERIODO_US = 100;  // 10 kHz
constexpr uint32_t MUESTRAS = 20000;  // 2 s por escenario
constexpr uint32_t TARDE_US = 150;    // intervalo que cuenta como fallo
constexpr UBaseType_t PRIO_MUESTREO = 10;  // > carga (5) < WiFi
#if CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_ENTRADA = 6;  // libre: ni de arranque ni de flash
#else
constexpr int PIN_ENTRADA = 4;  // libre en ESP32, S3 y C3
#endif

struct Estadistica {
  int64_t dMin, dMax;   // intervalo mínimo y máximo (µs)
  double suma, suma2;   // para la media y la desviación típica
  uint32_t n, tarde, altos;
};

static TaskHandle_t tareaMuestreo = nullptr;
static SemaphoreHandle_t terminado;
static Estadistica est;

// ISR del temporizador: solo despierta a la tarea de muestreo.
static void IRAM_ATTR alarma() {
  BaseType_t despertar = pdFALSE;
  vTaskNotifyGiveFromISR(tareaMuestreo, &despertar);
  portYIELD_FROM_ISR(despertar);
}

static void muestreo(void*) {
  // La interrupción se instala en el núcleo que hace la llamada.
  hw_timer_t* t = timerBegin(1000000);  // 1 MHz: 1 tick = 1 µs
  timerAttachInterrupt(t, alarma);
  timerAlarm(t, PERIODO_US, true, 0);
  est = {INT64_MAX, 0, 0, 0, 0, 0, 0};
  int64_t previo = 0;
  for (uint32_t i = 0; i <= MUESTRAS; i++) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    int64_t ahora = esp_timer_get_time();
    est.altos += digitalRead(PIN_ENTRADA);  // la «muestra»
    if (i > 0) {
      int64_t d = ahora - previo;
      est.dMin = min(est.dMin, d);
      est.dMax = max(est.dMax, d);
      est.suma += d;
      est.suma2 += double(d) * d;
      est.n++;
      if (d > TARDE_US) est.tarde++;
    }
    previo = ahora;
  }
  timerEnd(t);
  xSemaphoreGive(terminado);
  vTaskDelete(nullptr);
}

// Ejecuta un escenario y escribe una fila de la tabla.
static void escenario(const char* nombre, BaseType_t nucleo,
                      bool conRed) {
  carga::activa = conRed;
  delay(500);  // deja que la carga de red arranque
  xTaskCreatePinnedToCore(muestreo, "muestreo", 4096, nullptr,
                          PRIO_MUESTREO, &tareaMuestreo, nucleo);
  xSemaphoreTake(terminado, portMAX_DELAY);
  carga::activa = false;
  double media = est.suma / est.n;
  double sigma = sqrt(est.suma2 / est.n - media * media);
  int64_t peor = max(est.dMax - int64_t(PERIODO_US),
                     int64_t(PERIODO_US) - est.dMin);
  Serial.printf("%-20s %7.2f %6.2f %6lld %6lld %6lld %6lu\n", nombre,
                media, sigma, est.dMin, est.dMax, peor,
                (unsigned long)est.tarde);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_ENTRADA, INPUT_PULLDOWN);
  terminado = xSemaphoreCreateBinary();
  carga::iniciar();
  Serial.printf("\n%s, %d núcleo(s). Red: %s\n", ESP.getChipModel(),
                NUCLEOS,
                WiFi.status() == WL_CONNECTED ? "UDP" : "escaneos");
  Serial.printf("Periodo nominal %lu µs, %lu muestras/escenario\n",
                (unsigned long)PERIODO_US, (unsigned long)MUESTRAS);
  Serial.println("Escenario            media  sigma   mín.   máx."
                 "  jitter  tarde");
  escenario("sin red, núcleo 0", 0, false);
  escenario("red, núcleo 0", 0, true);
  escenario("red, sin afinidad", tskNO_AFFINITY, true);
  if (NUCLEOS > 1) {
    escenario("sin red, núcleo 1", 1, false);
    escenario("red, núcleo 1", 1, true);
  }
  Serial.printf("Carga generada: %lu datagramas, %lu escaneos\n",
                (unsigned long)carga::paquetes,
                (unsigned long)carga::escaneos);
}

void loop() {
  delay(1000);
}
