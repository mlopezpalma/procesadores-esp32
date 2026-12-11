// detector.cpp — TensorFlow Lite Micro con el modelo person_detection
// (el mismo de 68b: entrada int8 de 96 × 96, salida softmax de dos
// clases). Igual que allí: arena en RAM interna si cabe y el píxel
// pasado a int8 restando 128.
#include "detector.h"
#include <Arduino.h>
#include <esp_heap_caps.h>
#include "person_detect_model_data.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"

namespace detector {

constexpr int TAM_ARENA = (100 + 60) * 1024;  // como en 68b
constexpr int PERSONA = 1;                    // índice de la salida
static tflite::MicroInterpreter* it = nullptr;

bool iniciar() {
  uint8_t* arena = (uint8_t*)heap_caps_malloc(
      TAM_ARENA, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  if (!arena)
    arena = (uint8_t*)heap_caps_malloc(TAM_ARENA, MALLOC_CAP_SPIRAM);
  if (!arena) return false;
  static tflite::MicroMutableOpResolver<5> ops;
  ops.AddAveragePool2D();
  ops.AddConv2D();
  ops.AddDepthwiseConv2D();
  ops.AddReshape();
  ops.AddSoftmax();
  static tflite::MicroInterpreter interprete(
      tflite::GetModel(g_person_detect_model_data), ops, arena,
      TAM_ARENA);
  if (interprete.AllocateTensors() != kTfLiteOk) return false;
  it = &interprete;
  return true;
}

float probabilidad(const uint8_t* gris) {
  int8_t* e = it->input(0)->data.int8;
  for (int i = 0; i < LADO * LADO; i++) e[i] = int8_t(gris[i] - 128);
  if (it->Invoke() != kTfLiteOk) return 0;
  const TfLiteTensor* s = it->output(0);
  return (s->data.int8[PERSONA] - s->params.zero_point) *
         s->params.scale;
}

}  // namespace detector
