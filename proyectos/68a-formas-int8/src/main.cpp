// Capítulo 68, proyecto 68a — Clasificador de formas 32×32 en int8.
// La red (dos convoluciones y una capa densa) se entrenó en el PC con
// python/tinyml/entrenar.py sobre imágenes sintéticas. Aquí corre de
// dos maneras: con TensorFlow Lite Micro, que viene compilado en el
// núcleo 3.3.13 (esp-tflite-micro), y con red_int8.h, una inferencia
// mínima escrita para el libro. Al arrancar compara las dos con la
// salida de TFLite en Python; después clasifica las imágenes de prueba
// una a una cada 2 s. No necesita nada conectado a la placa.
#include <Arduino.h>
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "modelo_formas.h"
#include "autoprueba.h"

// Arena de TFLite Micro: tensores intermedios y estructuras internas.
// Los tensores vivos a la vez suman como mucho 10 KB; el resto es
// margen para el intérprete (arena_used_bytes() da lo que usa).
constexpr int TAM_ARENA = 24 * 1024;
alignas(16) static uint8_t arena[TAM_ARENA];
static int8_t trabajo[2 * formas_tam_max];  // para red_int8
static tflite::MicroInterpreter* interprete = nullptr;

void setup() {
  Serial.begin(115200);
  delay(1000);
  const tflite::Model* modelo = tflite::GetModel(modelo_formas);
  if (modelo->version() != TFLITE_SCHEMA_VERSION) {
    Serial.println("El .tflite tiene otra versión de esquema");
    while (true) delay(1000);
  }
  // Solo las operaciones que usa la red: ahorra flash frente a
  // registrarlas todas.
  static tflite::MicroMutableOpResolver<4> operaciones;
  operaciones.AddConv2D();
  operaciones.AddMaxPool2D();
  operaciones.AddReshape();
  operaciones.AddFullyConnected();
  static tflite::MicroInterpreter it(modelo, operaciones, arena,
                                     TAM_ARENA);
  if (it.AllocateTensors() != kTfLiteOk) {
    Serial.println("La arena es pequeña: súbela");
    while (true) delay(1000);
  }
  interprete = &it;
  Serial.printf("Modelo: %u bytes; entrada %d bytes; %d clases\n",
                modelo_formas_bytes, formas_n_ent, formas_n_sal);
  autoprueba(it, red_formas, formas_prueba_ent, formas_prueba_sal,
             trabajo);
}

void loop() {
  static int k = 0;
  memcpy(interprete->input(0)->data.int8, formas_prueba_ent[k],
         formas_n_ent);
  interprete->Invoke();
  const int8_t* s = interprete->output(0)->data.int8;
  // softmax en coma flotante sobre los logitos descuantizados
  float p[formas_n_sal], suma = 0;
  int mejor = 0;
  for (int i = 0; i < formas_n_sal; i++) {
    p[i] = expf(red_int8::descuantizar(red_formas, s[i]));
    suma += p[i];
    if (s[i] > s[mejor]) mejor = i;
  }
  Serial.printf("Imagen %d: %-9s (%.0f %%); era %s\n", k,
                formas_clases[mejor], 100 * p[mejor] / suma,
                formas_clases[formas_prueba_clase[k]]);
  k = (k + 1) % formas_n_pruebas;
  delay(2000);
}
