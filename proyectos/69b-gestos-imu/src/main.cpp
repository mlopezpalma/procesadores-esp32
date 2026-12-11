// Capítulo 69, proyecto 69b — Reconocimiento de gestos con la IMU.
// Una tarea lee el MPU6050 a 50 Hz y guarda las 64 últimas muestras
// (1,28 s). Cada 16 muestras nuevas (0,32 s) pasa una copia de la
// ventana a la tarea de inferencia, que corre en el otro núcleo
// (capítulo «Los dos núcleos»): normaliza, cuantiza a int8, ejecuta la
// red con TensorFlow Lite Micro y avisa si ve un gesto con ≥ 80 %.
#include <Arduino.h>
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "imu.h"
#include "modelo_gestos.h"
#include "autoprueba.h"

constexpr int PASO = 16;  // muestras nuevas entre inferencias
constexpr float ESCALA_ACEL = 2.0f;    // g, como datos.ESCALA_ACEL
constexpr float ESCALA_GIRO = 500.0f;  // °/s, como datos.ESCALA_GIRO
constexpr float PROB_MINIMA = 0.80f;
constexpr int REPOSO = 0;  // índice de la clase «reposo»
// núcleo de la inferencia: el 0 si hay dos; si no, el único
constexpr BaseType_t NUCLEO_RED = 0;
constexpr BaseType_t NUCLEO_IMU = portNUM_PROCESSORS - 1;

struct Ventana {
  float v[MUESTRAS][6];
};
static QueueHandle_t cola;  // de longitud 1: la última ventana
constexpr int TAM_ARENA = 16 * 1024;
alignas(16) static uint8_t arena[TAM_ARENA];
static int8_t trabajo[2 * gestos_tam_max];

static void tareaIMU(void*) {
  static Ventana anillo;  // búfer circular
  static Ventana copia;
  int escritura = 0, nuevas = 0;
  TickType_t despertar = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&despertar, pdMS_TO_TICKS(1000 / FS_IMU));  // 20 ms
    leerIMU(anillo.v[escritura]);
    escritura = (escritura + 1) % MUESTRAS;
    if (++nuevas < PASO) continue;
    nuevas = 0;
    for (int k = 0; k < MUESTRAS; k++)  // de la más antigua a la última
      memcpy(copia.v[k], anillo.v[(escritura + k) % MUESTRAS],
             sizeof(copia.v[k]));
    xQueueOverwrite(cola, &copia);  // si la red va lenta, se pisa
  }
}

static void tareaRed(void* p) {
  auto* it = static_cast<tflite::MicroInterpreter*>(p);
  static Ventana w;
  int8_t* e = it->input(0)->data.int8;
  const int8_t* s = it->output(0)->data.int8;
  uint32_t ultimoAviso = 0;
  for (;;) {
    xQueueReceive(cola, &w, portMAX_DELAY);
    // misma normalización que en Python (datos.normalizar_gesto)
    for (int k = 0; k < MUESTRAS; k++)
      for (int c = 0; c < 6; c++) {
        float x = w.v[k][c] / (c < 3 ? ESCALA_ACEL : ESCALA_GIRO);
        e[k * 6 + c] = red_int8::cuantizar(red_gestos, x);
      }
    uint32_t t0 = micros();
    it->Invoke();
    uint32_t us = micros() - t0;
    float p[gestos_n_sal], suma = 0;
    int mejor = 0;
    for (int i = 0; i < gestos_n_sal; i++) {
      p[i] = expf(red_int8::descuantizar(red_gestos, s[i]));
      suma += p[i];
      if (s[i] > s[mejor]) mejor = i;
    }
    float prob = p[mejor] / suma;
    // un gesto se avisa una vez: la ventana se desliza y lo ve varias
    if (mejor != REPOSO && prob >= PROB_MINIMA &&
        millis() - ultimoAviso > 1000) {
      Serial.printf("GESTO: %s (%.0f %%), %lu µs, núcleo %d\n",
                    gestos_clases[mejor], 100 * prob, (unsigned long)us,
                    xPortGetCoreID());
      ultimoAviso = millis();
    }
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  static tflite::MicroMutableOpResolver<4> operaciones;
  operaciones.AddConv2D();
  operaciones.AddMaxPool2D();
  operaciones.AddReshape();
  operaciones.AddFullyConnected();
  static tflite::MicroInterpreter it(tflite::GetModel(modelo_gestos),
                                     operaciones, arena, TAM_ARENA);
  if (it.AllocateTensors() != kTfLiteOk) {
    Serial.println("La arena es pequeña: súbela");
    while (true) delay(1000);
  }
  autoprueba(it, red_gestos, gestos_prueba_ent, gestos_prueba_sal,
             trabajo);
  if (!iniciarIMU()) {
    Serial.println("MPU6050: no contesta en 0x68");
    while (true) delay(1000);
  }
  cola = xQueueCreate(1, sizeof(Ventana));
  xTaskCreatePinnedToCore(tareaIMU, "imu", 4096, nullptr, 5, nullptr,
                          NUCLEO_IMU);
  xTaskCreatePinnedToCore(tareaRed, "red", 8192, &it, 4, nullptr,
                          NUCLEO_RED);
  Serial.println("Haz un gesto: sacudida, círculo, giro o golpe");
}

void loop() { vTaskDelete(nullptr); }  // todo lo hacen las dos tareas
