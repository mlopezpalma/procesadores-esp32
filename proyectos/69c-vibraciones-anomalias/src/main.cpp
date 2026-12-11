// Capítulo 69, proyecto 69c — Anomalías de vibración con un
// autocodificador int8. El ICM-42688-P mide el eje z a 1 kHz (como en
// el proyecto 21d); una tarea en un núcleo junta ventanas de 256
// muestras y otra, en el otro núcleo, calcula 32 bandas de energía,
// las normaliza con la media y la desviación de la máquina sana y
// las reconstruye con la red. Dos detectores:
//   - error de reconstrucción > umbral_error: el espectro cambió de
//   forma;
//   - valor eficaz > umbral_rms: la máquina vibra más (desequilibrio).
// La alarma salta con 3 ventanas seguidas fuera de lo normal. La orden
// «v» envía la siguiente ventana en bruto para capturar datos reales.
#include <Arduino.h>
#include <Wire.h>
#include <ICM42688.h>
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "bandas.h"
#include "normalizacion.h"
#include "modelo_vibraciones.h"
#include "autoprueba.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#else  // C3 y C6: el 8 y el 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif
#if CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_INT1 = 2;  // en el C6, el 4 es pin de arranque
#else
constexpr int PIN_INT1 = 4;  // INT1 del ICM-42688-P: dato listo
#endif
constexpr int SEGUIDAS = 3;  // ventanas para dar alarma
constexpr BaseType_t NUCLEO_RED = 0;
constexpr BaseType_t NUCLEO_SENSOR = portNUM_PROCESSORS - 1;

struct Ventana {
  float x[N_VENTANA];
};
static ICM42688 icm(Wire, 0x68);
static TaskHandle_t tareaSensor = nullptr;
static QueueHandle_t cola;
static volatile bool volcar = false;  // orden «v»
constexpr int TAM_ARENA = 8 * 1024;
alignas(16) static uint8_t arena[TAM_ARENA];
static int8_t trabajo[2 * vibraciones_tam_max];

static void IRAM_ATTR datoListo() {
  BaseType_t d = pdFALSE;
  vTaskNotifyGiveFromISR(tareaSensor, &d);
  portYIELD_FROM_ISR(d);
}

static void muestrear(void*) {
  static Ventana w;
  for (;;) {
    for (int i = 0; i < N_VENTANA; i++) {
      if (!ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(50))) {
        Serial.println("Sin interrupción de dato listo: revisa INT1");
        i = -1;  // vuelve a empezar
        continue;
      }
      icm.getAGT();
      w.x[i] = icm.accZ();  // en g
    }
    xQueueSend(cola, &w, 0);  // si está llena, se pierde
  }
}

static void analizar(void* p) {
  auto* it = static_cast<tflite::MicroInterpreter*>(p);
  static Ventana w;
  float b[N_BANDAS];
  int8_t* e = it->input(0)->data.int8;
  const int8_t* s = it->output(0)->data.int8;
  int fuera = 0, n = 0;
  for (;;) {
    xQueueReceive(cola, &w, portMAX_DELAY);
    if (volcar) {  // captura de datos reales
      Serial.printf("VENTANA %d 1\n", N_VENTANA);
      for (float v : w.x) Serial.printf("%.5f\n", v);
      Serial.println("FIN");
      volcar = false;
    }
    float media = 0, rms = 0;
    for (float v : w.x) media += v;
    media /= N_VENTANA;
    for (float v : w.x) rms += (v - media) * (v - media);
    rms = sqrtf(rms / N_VENTANA);
    bandas(w.x, b);
    for (int i = 0; i < N_BANDAS; i++)
      e[i] = red_int8::cuantizar(
          red_vibraciones, (b[i] - banda_media[i]) / banda_desv[i]);
    it->Invoke();
    float error = 0;  // error cuadrático medio
    for (int i = 0; i < N_BANDAS; i++) {
      float ent = (int32_t(e[i]) - red_vibraciones.cero_ent) *
                  red_vibraciones.esc_ent;
      float d = red_int8::descuantizar(red_vibraciones, s[i]) - ent;
      error += d * d / N_BANDAS;
    }
    bool espectro = error > umbral_error, nivel = rms > umbral_rms;
    fuera = (espectro || nivel) ? fuera + 1 : 0;
    if (fuera == SEGUIDAS)
      Serial.printf("ALARMA: %s%s\n",
                    espectro ? "espectro distinto " : "",
                    nivel ? "vibración alta" : "");
    if (++n % 4 == 0)  // ≈ una línea por segundo
      Serial.printf(
          "error %.2f (umbral %.2f)  rms %.4f g (umbral %.4f)  %s\n",
          error, umbral_error, rms, umbral_rms,
          fuera ? "FUERA" : "normal");
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  static tflite::MicroMutableOpResolver<1> operaciones;
  operaciones.AddFullyConnected();
  static tflite::MicroInterpreter it(
      tflite::GetModel(modelo_vibraciones), operaciones, arena,
      TAM_ARENA);
  if (it.AllocateTensors() != kTfLiteOk) {
    Serial.println("La arena es pequeña: súbela");
    while (true) delay(1000);
  }
  autoprueba(it, red_vibraciones, vibraciones_prueba_ent,
             vibraciones_prueba_sal, trabajo);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (icm.begin() < 0) {
    Serial.println("ICM-42688-P: no contesta en 0x68");
    while (true) delay(1000);
  }
  icm.setAccelFS(ICM42688::gpm4);
  icm.setAccelODR(ICM42688::odr1k);
  icm.enableDataReadyInterrupt();
  cola = xQueueCreate(2, sizeof(Ventana));
  xTaskCreatePinnedToCore(muestrear, "sensor", 4096, nullptr, 6,
                          &tareaSensor, NUCLEO_SENSOR);
  xTaskCreatePinnedToCore(analizar, "red", 8192, &it, 4, nullptr,
                          NUCLEO_RED);
  pinMode(PIN_INT1, INPUT);
  attachInterrupt(PIN_INT1, datoListo, RISING);
}

void loop() {
  if (Serial.available() && Serial.read() == 'v') volcar = true;
  delay(50);
}
