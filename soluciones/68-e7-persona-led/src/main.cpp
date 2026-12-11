// Capítulo 68, ejercicio 7 — 68b con un LED de aviso. El LED se
// enciende cuando la probabilidad de persona pasa del 60 % en TRES
// imágenes seguidas y se apaga con tres seguidas por debajo: una
// imagen suelta (un reflejo, un movimiento) no basta para cambiar.
// Basado en el proyecto 68b — ¿Hay una persona? TensorFlow Lite Micro
// con el modelo person_detection de Espressif/Google (≈ 300 KB, int8,
// entrada 96×96 en gris, salida «no persona» / «persona»). La cámara da
// directamente 96×96 en escala de grises; cada píxel (0…255) se pasa a
// int8 restando 128, como en el ejemplo original. Imprime la
// probabilidad de persona y el tiempo de la inferencia.
#include <Arduino.h>
#include <esp_heap_caps.h>
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "camara.h"
#include "person_detect_model_data.h"

// 100 KB para los tensores más 60 KB de memoria auxiliar de ESP-NN,
// los valores del ejemplo main_functions.cc de esp-tflite-micro.
constexpr int TAM_ARENA = (100 + 60) * 1024;
constexpr int LADO = 96;
constexpr int PERSONA = 1;  // índice de la salida «persona»
constexpr float UMBRAL = 0.6f;
constexpr int SEGUIDAS = 3;
// LED con 330 Ω a GND en un pin libre. Ejemplo: GPIO14 en la
// ESP32-CAM (es de la tarjeta SD, que aquí no se usa) y GPIO1 en el
// S3; comprueba el patillaje de tu placa antes de conectarlo.
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_LED = 14;
#else
constexpr int PIN_LED = 1;
#endif
static tflite::MicroInterpreter* it = nullptr;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  delay(1000);
  if (!iniciarCamara(PIXFORMAT_GRAYSCALE, FRAMESIZE_96X96)) {
    Serial.println(
        "La cámara no arranca: revisa la placa elegida en camara.h");
    while (true) delay(1000);
  }
  // la arena, mejor en RAM interna (más rápida); si no cabe, en PSRAM
  uint8_t* arena = (uint8_t*)heap_caps_malloc(
      TAM_ARENA, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  if (!arena)
    arena = (uint8_t*)heap_caps_malloc(TAM_ARENA, MALLOC_CAP_SPIRAM);
  static tflite::MicroMutableOpResolver<5> operaciones;
  operaciones.AddAveragePool2D();
  operaciones.AddConv2D();
  operaciones.AddDepthwiseConv2D();
  operaciones.AddReshape();
  operaciones.AddSoftmax();
  static tflite::MicroInterpreter interprete(
      tflite::GetModel(g_person_detect_model_data), operaciones, arena,
      TAM_ARENA);
  if (!arena || interprete.AllocateTensors() != kTfLiteOk) {
    Serial.println("Sin memoria para la arena");
    while (true) delay(1000);
  }
  it = &interprete;
  Serial.printf("Modelo: %d bytes; arena usada: %u bytes\n",
                g_person_detect_model_data_len,
                unsigned(it->arena_used_bytes()));
}

void loop() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) return;
  int8_t* e = it->input(0)->data.int8;
  for (int i = 0; i < LADO * LADO; i++) e[i] = int8_t(fb->buf[i] - 128);
  esp_camera_fb_return(fb);
  uint32_t t0 = micros();
  it->Invoke();
  uint32_t us = micros() - t0;
  TfLiteTensor* s = it->output(0);
  float p =
      (s->data.int8[PERSONA] - s->params.zero_point) * s->params.scale;
  // histéresis por cuenta: cambia tras SEGUIDAS imágenes iguales
  static int racha = 0;
  static bool encendido = false;
  bool ahora = p >= UMBRAL;
  racha = (ahora != encendido) ? racha + 1 : 0;
  if (racha >= SEGUIDAS) {
    encendido = ahora;
    racha = 0;
    digitalWrite(PIN_LED, encendido);
    Serial.println(encendido ? "LED encendido" : "LED apagado");
  }
  Serial.printf("persona: %3.0f %%  (%lu ms)\n", 100 * p,
                (unsigned long)(us / 1000));
  delay(200);
}
