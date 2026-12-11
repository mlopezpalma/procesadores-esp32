// Capítulo 8, caso 8 — Condición de carrera provocada a propósito.
// Dos tareas suman 1 a un contador compartido 200 000 veces cada una.
// Sin protección se pierden incrementos; con un spinlock (portMUX),
// con std::atomic o con un mutex de FreeRTOS, no. Se cuenta lo que se
// pierde y se mide cuánto cuesta cada arreglo, en uno y dos núcleos.
#include <Arduino.h>
#include <esp_timer.h>
#include <atomic>

constexpr int NUCLEOS = portNUM_PROCESSORS;
constexpr uint32_t VECES = 200000;  // incrementos por tarea

enum Metodo { NINGUNO, SPINLOCK, ATOMICO, MUTEX };
const char* const NOMBRES[] = {"sin protección", "spinlock portMUX",
                               "std::atomic", "mutex FreeRTOS"};

static volatile uint32_t contador = 0;
static std::atomic<uint32_t> contadorAtomico{0};
static portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
static SemaphoreHandle_t mutex;
static SemaphoreHandle_t hecho;
static volatile Metodo metodo;

static void tareaSumar(void*) {
  for (uint32_t i = 0; i < VECES; i++) {
    switch (metodo) {
      case NINGUNO:  // leer, sumar y escribir: tres pasos separables
        contador = contador + 1;
        break;
      case SPINLOCK:
        taskENTER_CRITICAL(&cerrojo);
        contador = contador + 1;
        taskEXIT_CRITICAL(&cerrojo);
        break;
      case ATOMICO:  // una sola operación indivisible del hardware
        contadorAtomico.fetch_add(1, std::memory_order_relaxed);
        break;
      case MUTEX:
        xSemaphoreTake(mutex, portMAX_DELAY);
        contador = contador + 1;
        xSemaphoreGive(mutex);
        break;
    }
  }
  xSemaphoreGive(hecho);
  vTaskDelete(nullptr);
}

// Lanza las dos tareas (en núcleos nA y nB) y escribe una fila.
static void probar(Metodo m, BaseType_t nA, BaseType_t nB) {
  metodo = m;
  contador = 0;
  contadorAtomico = 0;
  int64_t t0 = esp_timer_get_time();
  xTaskCreatePinnedToCore(tareaSumar, "A", 3072, nullptr, 5, nullptr,
                          nA);
  xTaskCreatePinnedToCore(tareaSumar, "B", 3072, nullptr, 5, nullptr,
                          nB);
  xSemaphoreTake(hecho, portMAX_DELAY);
  xSemaphoreTake(hecho, portMAX_DELAY);
  int64_t t = esp_timer_get_time() - t0;
  uint32_t final = m == ATOMICO ? contadorAtomico.load() : contador;
  uint32_t perdidos = 2 * VECES - final;
  Serial.printf("%-17s %d/%d %8lu %8lu %8.1f %7.0f\n", NOMBRES[m],
                int(nA), int(nB), (unsigned long)final,
                (unsigned long)perdidos, t / 1000.0,
                t * 1000.0 / (2 * VECES));
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  mutex = xSemaphoreCreateMutex();
  hecho = xSemaphoreCreateCounting(2, 0);
  Serial.printf("\n%s, %d núcleo(s); esperado %lu\n",
                ESP.getChipModel(), NUCLEOS,
                (unsigned long)(2 * VECES));
  Serial.println("Método          núcleos    final  perdidos"
                 "   t (ms)  ns/inc");
  int u = NUCLEOS - 1;
  for (int m = NINGUNO; m <= MUTEX; m++) {  // las dos en un núcleo
    probar(Metodo(m), u, u);
  }
  if (NUCLEOS > 1) {
    for (int m = NINGUNO; m <= MUTEX; m++) {  // una en cada núcleo
      probar(Metodo(m), 0, 1);
    }
  }
}

void loop() {
  delay(1000);
}
