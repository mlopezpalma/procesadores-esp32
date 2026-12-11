// Capítulo 69, ejercicio 8 — Un LED controlado con gestos.
// Igual que 69b (IMU a 50 Hz en un núcleo, red en el otro), pero cada
// gesto actúa sobre un LED con LEDC (12 bits, 5 kHz):
//   sacudida → enciende o apaga;  giro → +25 %;  golpe → −25 %.
#include <Arduino.h>
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "imu.h"
#include "modelo_gestos.h"

// LED con 330 Ω a GND en un pin sin función de arranque
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_LED = 18;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_LED = 4;
#else  // C3 y C6
constexpr int PIN_LED = 10;
#endif
constexpr int BITS = 12, MAXIMO = (1 << BITS) - 1;
constexpr int PASO_LED = MAXIMO / 4;  // 25 %
constexpr int SACUDIDA = 1, GIRO = 3, GOLPE = 4;  // índices de clase
constexpr int PASO = 16;
constexpr float PROB_MINIMA = 0.80f;

struct Ventana {
  float v[MUESTRAS][6];
};
static QueueHandle_t cola;
constexpr int TAM_ARENA = 16 * 1024;
alignas(16) static uint8_t arena[TAM_ARENA];

static void tareaIMU(void*) {
  static Ventana anillo, copia;
  int escritura = 0, nuevas = 0;
  TickType_t despertar = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&despertar, pdMS_TO_TICKS(20));
    leerIMU(anillo.v[escritura]);
    escritura = (escritura + 1) % MUESTRAS;
    if (++nuevas < PASO) continue;
    nuevas = 0;
    for (int k = 0; k < MUESTRAS; k++)
      memcpy(copia.v[k], anillo.v[(escritura + k) % MUESTRAS],
             sizeof(copia.v[k]));
    xQueueOverwrite(cola, &copia);
  }
}

// Aplica un gesto al LED: devuelve el nuevo brillo.
static int aplicar(int gesto, int brillo, bool& encendido) {
  if (gesto == SACUDIDA) encendido = !encendido;
  if (gesto == GIRO) brillo = min(MAXIMO, brillo + PASO_LED);
  if (gesto == GOLPE) brillo = max(0, brillo - PASO_LED);
  ledcWrite(PIN_LED, encendido ? brillo : 0);
  return brillo;
}

static void tareaRed(void* p) {
  auto* it = static_cast<tflite::MicroInterpreter*>(p);
  static Ventana w;
  int8_t* e = it->input(0)->data.int8;
  const int8_t* s = it->output(0)->data.int8;
  uint32_t ultimo = 0;
  int brillo = MAXIMO / 2;
  bool encendido = false;
  for (;;) {
    xQueueReceive(cola, &w, portMAX_DELAY);
    for (int k = 0; k < MUESTRAS; k++)
      for (int c = 0; c < 6; c++)
        e[k * 6 + c] = red_int8::cuantizar(
            red_gestos, w.v[k][c] / (c < 3 ? 2.0f : 500.0f));
    it->Invoke();
    float p[gestos_n_sal], suma = 0;
    int mejor = 0;
    for (int i = 0; i < gestos_n_sal; i++) {
      p[i] = expf(red_int8::descuantizar(red_gestos, s[i]));
      suma += p[i];
      if (s[i] > s[mejor]) mejor = i;
    }
    if (p[mejor] / suma < PROB_MINIMA || millis() - ultimo < 1000)
      continue;
    if (mejor == SACUDIDA || mejor == GIRO || mejor == GOLPE) {
      brillo = aplicar(mejor, brillo, encendido);
      ultimo = millis();
      Serial.printf("%s → LED %s, brillo %d %%\n", gestos_clases[mejor],
                    encendido ? "encendido" : "apagado",
                    100 * brillo / MAXIMO);
    }
  }
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_LED, 5000, BITS);  // API 3.x: pin, frecuencia, bits
  ledcWrite(PIN_LED, 0);
  static tflite::MicroMutableOpResolver<4> operaciones;
  operaciones.AddConv2D();
  operaciones.AddMaxPool2D();
  operaciones.AddReshape();
  operaciones.AddFullyConnected();
  static tflite::MicroInterpreter it(tflite::GetModel(modelo_gestos),
                                     operaciones, arena, TAM_ARENA);
  if (it.AllocateTensors() != kTfLiteOk || !iniciarIMU()) {
    Serial.println("Falta arena o no contesta el MPU6050");
    while (true) delay(1000);
  }
  cola = xQueueCreate(1, sizeof(Ventana));
  xTaskCreatePinnedToCore(tareaIMU, "imu", 4096, nullptr, 5, nullptr,
                          portNUM_PROCESSORS - 1);
  xTaskCreatePinnedToCore(tareaRed, "red", 8192, &it, 4, nullptr, 0);
}

void loop() { vTaskDelete(nullptr); }
