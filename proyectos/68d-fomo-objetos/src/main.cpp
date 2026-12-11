// Capítulo 68, proyecto 68d — Detector de objetos al estilo FOMO.
// Una red totalmente convolucional (entrenada en el PC con imágenes
// sintéticas de discos y anillos) convierte una imagen de 96×96 en una
// rejilla de 12×12 celdas con la probabilidad de cada clase. No da
// cajas: da dónde está el centro de cada objeto. Al arrancar se
// comprueba con las pruebas de Python; después trabaja con la cámara.
#include <Arduino.h>
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "camara.h"
#include "fomo.h"
#include "modelo_objetos.h"
#include "autoprueba.h"

constexpr int LADO = 96;
constexpr float UMBRAL = 0.5f;
constexpr int TAM_ARENA =
    40 * 1024;  // tensores: 9 KB + 18 KB vivos a la vez
alignas(16) static uint8_t arena[TAM_ARENA];
static int8_t trabajo[2 * objetos_tam_max];
static tflite::MicroInterpreter* it = nullptr;

void setup() {
  Serial.begin(115200);
  delay(1000);
  static tflite::MicroMutableOpResolver<1> operaciones;
  operaciones.AddConv2D();
  static tflite::MicroInterpreter interprete(
      tflite::GetModel(modelo_objetos), operaciones, arena, TAM_ARENA);
  if (interprete.AllocateTensors() != kTfLiteOk) {
    Serial.println("La arena es pequeña: súbela");
    while (true) delay(1000);
  }
  it = &interprete;
  autoprueba(interprete, red_objetos, objetos_prueba_ent,
             objetos_prueba_sal, trabajo);
  if (!iniciarCamara(PIXFORMAT_GRAYSCALE, FRAMESIZE_96X96)) {
    Serial.println("La cámara no arranca");
    while (true) delay(1000);
  }
}

void loop() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) return;
  int8_t* e = it->input(0)->data.int8;
  for (int i = 0; i < LADO * LADO; i++)  // 0…255 → x = p/255 → int8
    e[i] = red_int8::cuantizar(red_objetos, fb->buf[i] / 255.0f);
  esp_camera_fb_return(fb);
  uint32_t t0 = micros();
  it->Invoke();
  uint32_t us = micros() - t0;
  // softmax de cada celda en coma flotante
  static float prob[REJILLA][REJILLA][CLASES];
  const int8_t* s = it->output(0)->data.int8;
  for (int c = 0; c < REJILLA * REJILLA; c++) {
    float suma = 0, *p = &prob[c / REJILLA][c % REJILLA][0];
    for (int k = 0; k < CLASES; k++) {
      p[k] =
          expf(red_int8::descuantizar(red_objetos, s[c * CLASES + k]));
      suma += p[k];
    }
    for (int k = 0; k < CLASES; k++) p[k] /= suma;
  }
  Objeto obj[16];
  int n = centros(prob, UMBRAL, obj, 16);
  Serial.printf("%d objetos (%lu ms):", n, (unsigned long)(us / 1000));
  for (int k = 0; k < n; k++)
    Serial.printf("  %s (%.0f, %.0f) %.0f %%",
                  objetos_clases[obj[k].clase], obj[k].x, obj[k].y,
                  100 * obj[k].p);
  Serial.println();
  delay(300);
}
