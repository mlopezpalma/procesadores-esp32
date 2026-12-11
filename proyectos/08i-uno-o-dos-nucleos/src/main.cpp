// Capítulo 8, caso 9 — El mismo programa en chips de uno y dos núcleos.
// Cuenta los primos menores que 300 000 por división de prueba,
// repartidos en tantas tareas como núcleos tenga el chip. Además usa
// esp_ipc_call para ejecutar una función en el otro núcleo (solo si
// hay dos) e informa del núcleo LP del C6.
#include <Arduino.h>
#include <esp_timer.h>
#if !CONFIG_FREERTOS_UNICORE
#include <esp_ipc.h>
#endif

constexpr int NUCLEOS = portNUM_PROCESSORS;  // fijado al compilar
constexpr uint32_t LIMITE = 300000;

struct Parte {
  int indice, de;  // esta es la parte 'indice' de 'de' partes
  uint32_t primos;
};
static SemaphoreHandle_t hecho;

static bool esPrimo(uint32_t n) {
  for (uint32_t d = 3; d * d <= n; d += 2) {
    if (n % d == 0) return false;
  }
  return true;
}

// Impares 3, 5, 7… repartidos en peine: la parte i toma uno de cada
// 'de', así las dos partes tienen números grandes y pequeños.
static void tareaPrimos(void* arg) {
  auto* p = static_cast<Parte*>(arg);
  p->primos = 0;
  for (uint32_t n = 3 + 2 * p->indice; n < LIMITE; n += 2 * p->de) {
    p->primos += esPrimo(n);
  }
  xSemaphoreGive(hecho);
  vTaskDelete(nullptr);
}

// Cuenta los primos con 'tareas' tareas, la i en el núcleo i.
static int64_t contar(int tareas, uint32_t& total) {
  Parte partes[2];
  int64_t t0 = esp_timer_get_time();
  for (int i = 0; i < tareas; i++) {
    partes[i] = {i, tareas, 0};
    xTaskCreatePinnedToCore(tareaPrimos, "primos", 3072, &partes[i],
                            5, nullptr, i);
  }
  for (int i = 0; i < tareas; i++) xSemaphoreTake(hecho, portMAX_DELAY);
  total = 1;  // el 2, que no es impar
  for (int i = 0; i < tareas; i++) total += partes[i].primos;
  return esp_timer_get_time() - t0;
}

#if !CONFIG_FREERTOS_UNICORE
// Se ejecuta en el otro núcleo, dentro de su tarea IPC.
static void enElOtro(void* arg) {
  *static_cast<int*>(arg) = xPortGetCoreID();
}
#endif

void setup() {
  Serial.begin(115200);
  delay(1500);
  hecho = xSemaphoreCreateCounting(2, 0);
  Serial.printf("\n%s: %d núcleo(s) a %lu MHz; loop() en el %d "
                "(CONFIG_ARDUINO_RUNNING_CORE = %d)\n",
                ESP.getChipModel(), NUCLEOS,
                (unsigned long)getCpuFrequencyMhz(), xPortGetCoreID(),
                CONFIG_ARDUINO_RUNNING_CORE);
  uint32_t total = 0;
  for (int tareas = 1; tareas <= NUCLEOS; tareas++) {
    int64_t t = contar(tareas, total);
    Serial.printf("Primos < %lu: %lu en %.1f ms con %d tarea(s)\n",
                  (unsigned long)LIMITE, (unsigned long)total,
                  t / 1000.0, tareas);
  }
#if !CONFIG_FREERTOS_UNICORE
  int otro = -1;
  esp_ipc_call_blocking(1 - xPortGetCoreID(), enElOtro, &otro);
  Serial.printf("esp_ipc_call: la función corrió en el núcleo %d\n",
                otro);
#endif
#if CONFIG_SOC_LP_CORE_SUPPORTED && !CONFIG_ULP_COPROC_ENABLED
  Serial.println("Este chip tiene núcleo LP, pero el núcleo Arduino "
                 "3.3.13 se compila sin el componente ULP: el LP core "
                 "se programa con ESP-IDF (ejercicio del capítulo).");
#endif
}

void loop() {
  delay(1000);
}
