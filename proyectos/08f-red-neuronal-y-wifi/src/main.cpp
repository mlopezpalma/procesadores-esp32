// Capítulo 8, caso 6 — Inferencia en un núcleo y red en el otro.
// Una red neuronal densa 64→128→64→8, escrita a mano y con pesos
// fijos (generados con una semilla constante), clasifica ventanas de
// un sensor simulado. La pila WiFi trabaja a la vez en el núcleo 0.
// Se mide inferencias/s y latencia con la red en el mismo núcleo
// que la inferencia y en el otro.
#include <Arduino.h>
#include <esp_timer.h>
#include "carga_red.h"

constexpr int E = 64, O1 = 128, O2 = 64, S = 8;  // tamaños de capa
constexpr uint32_t DURACION_MS = 3000;

// Pesos y sesgos en arrays estáticos: 17 096 parámetros, ≈ 67 KB.
static float peso1[O1][E], sesgo1[O1];
static float peso2[O2][O1], sesgo2[O2];
static float peso3[S][O2], sesgo3[S];

// Rellena los pesos con valores fijos en [-0,25, 0,25). Una red real
// traería aquí los pesos entrenados en el PC (capítulo 52).
static void cargarPesos() {
  uint32_t semilla = 2026;
  auto azar = [&semilla]() {
    semilla = semilla * 1664525u + 1013904223u;
    return (int32_t(semilla >> 8) / 16777216.0f - 0.5f) * 0.5f;
  };
  for (auto& f : peso1) for (auto& w : f) w = azar();
  for (auto& f : peso2) for (auto& w : f) w = azar();
  for (auto& f : peso3) for (auto& w : f) w = azar();
  for (auto& b : sesgo1) b = azar();
  for (auto& b : sesgo2) b = azar();
  for (auto& b : sesgo3) b = azar();
}

// Capa densa: y = ReLU(W·x + b). 'relu' falso en la capa de salida.
template <int NS, int NE>
static void densa(const float (&W)[NS][NE], const float (&b)[NS],
                  const float* x, float* y, bool relu) {
  for (int i = 0; i < NS; i++) {
    float acc = b[i];
    for (int j = 0; j < NE; j++) acc += W[i][j] * x[j];
    y[i] = relu && acc < 0 ? 0 : acc;
  }
}

// Una inferencia completa; devuelve la clase más probable.
static int inferir(const float* entrada) {
  static float h1[O1], h2[O2], salida[S];
  densa(peso1, sesgo1, entrada, h1, true);
  densa(peso2, sesgo2, h1, h2, true);
  densa(peso3, sesgo3, h2, salida, false);
  int mejor = 0;  // softmax no hace falta para elegir la clase
  for (int i = 1; i < S; i++) if (salida[i] > salida[mejor]) mejor = i;
  return mejor;
}

// ---------------- Tarea de inferencia ------------------------------
static volatile bool enMarcha = false;
static volatile uint32_t inferencias = 0;
static volatile int64_t latMax = 0, latSuma = 0;
static SemaphoreHandle_t fin;

static void tareaInferencia(void*) {
  float ventana[E];
  uint32_t k = 0;
  while (enMarcha) {
    for (int i = 0; i < E; i++) {  // ventana del «acelerómetro»
      ventana[i] = sinf(0.2f * (k + i)) + 0.1f * ((k * 7 + i) % 5);
    }
    int64_t t0 = esp_timer_get_time();
    volatile int clase = inferir(ventana);
    int64_t lat = esp_timer_get_time() - t0;
    (void)clase;
    latSuma = latSuma + lat;
    if (lat > latMax) latMax = lat;
    inferencias = inferencias + 1;
    k++;
  }
  xSemaphoreGive(fin);
  vTaskDelete(nullptr);
}

static void medir(const char* nombre, BaseType_t nucleo, bool red) {
  carga::activa = red;
  delay(500);
  inferencias = 0;
  latMax = latSuma = 0;
  uint32_t p0 = carga::paquetes, e0 = carga::escaneos;
  enMarcha = true;
  xTaskCreatePinnedToCore(tareaInferencia, "nn", 4096, nullptr, 4,
                          nullptr, nucleo);
  delay(DURACION_MS);
  enMarcha = false;
  xSemaphoreTake(fin, portMAX_DELAY);
  carga::activa = false;
  Serial.printf("%-22s %8.1f %8.1f %8lld %6lu %5lu\n", nombre,
                inferencias * 1000.0 / DURACION_MS,
                double(latSuma) / inferencias, latMax,
                (unsigned long)(carga::paquetes - p0),
                (unsigned long)(carga::escaneos - e0));
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  cargarPesos();
  fin = xSemaphoreCreateBinary();
  carga::iniciar();
  Serial.printf("\n%s, %d núcleo(s). Red: %s\n", ESP.getChipModel(),
                portNUM_PROCESSORS,
                WiFi.status() == WL_CONNECTED ? "UDP" : "escaneos");
  Serial.println("Montaje                 inf/s  lat.µs  máx.µs"
                 "  dgram  escan");
  medir("sin red, núcleo 1", 1, false);
  medir("red + NN en núcleo 0", 0, true);
  medir("red 0, NN en núcleo 1", 1, true);
}

void loop() {
  delay(1000);
}
