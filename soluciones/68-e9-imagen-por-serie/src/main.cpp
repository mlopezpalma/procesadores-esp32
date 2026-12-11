// Capítulo 68, ejercicio 9 — Clasificar una imagen que llega del PC.
// Protocolo: el PC envía el byte 'i' y 1024 bytes (píxeles 0…255 de
// una imagen de 32×32, por filas); la placa responde con una línea
// «CLASE nombre porcentaje». python -m tinyml.enviar_imagen hace de PC.
#include <Arduino.h>
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "modelo_formas.h"

constexpr int TAM_ARENA = 24 * 1024;
alignas(16) static uint8_t arena[TAM_ARENA];
static tflite::MicroInterpreter* it = nullptr;
static uint8_t pixeles[formas_n_ent];

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(2000);  // la imagen debe llegar en 2 s
  static tflite::MicroMutableOpResolver<4> operaciones;
  operaciones.AddConv2D();
  operaciones.AddMaxPool2D();
  operaciones.AddReshape();
  operaciones.AddFullyConnected();
  static tflite::MicroInterpreter interprete(
      tflite::GetModel(modelo_formas), operaciones, arena, TAM_ARENA);
  if (interprete.AllocateTensors() != kTfLiteOk) {
    Serial.println("ERROR arena");
    while (true) delay(1000);
  }
  it = &interprete;
  Serial.println("LISTO");
}

void loop() {
  if (!Serial.available() || Serial.read() != 'i') return;
  size_t n = Serial.readBytes(pixeles, sizeof pixeles);
  if (n != sizeof pixeles) {
    Serial.printf("ERROR %u bytes\n", unsigned(n));
    return;
  }
  int8_t* e = it->input(0)->data.int8;
  for (int i = 0; i < formas_n_ent; i++)
    e[i] = red_int8::cuantizar(red_formas, pixeles[i] / 255.0f);
  it->Invoke();
  const int8_t* s = it->output(0)->data.int8;
  float p[formas_n_sal], suma = 0;
  int mejor = 0;
  for (int i = 0; i < formas_n_sal; i++) {
    p[i] = expf(red_int8::descuantizar(red_formas, s[i]));
    suma += p[i];
    if (s[i] > s[mejor]) mejor = i;
  }
  Serial.printf("CLASE %s %.1f\n", formas_clases[mejor],
                100 * p[mejor] / suma);
}
