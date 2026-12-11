// Capítulo 21, proyecto 21f — La IMU a 1 kHz en un núcleo y la fusión
// en el otro. Un temporizador hardware despierta cada 1 ms a la tarea
// de muestreo, que lee el MPU6050 (14 bytes a 400 kHz) y mete la
// muestra en una cola. La tarea de procesado, en el otro núcleo,
// saca las muestras y aplica los tres filtros de filtros_imu.h (del
// proyecto 21e). Sin sensor, la muestreadora simula un balanceo.
#include <Arduino.h>
#include <Wire.h>
#include <esp_timer.h>
#include "filtros_imu.h"
#include "mpu6050_crudo.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#else  // C3 y C6: el 8 y el 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif
constexpr uint32_t PERIODO_US = 1000;      // 1 kHz
constexpr float DT = PERIODO_US * 1e-6f;
// Con dos núcleos: muestreo en el 1 y procesado en el 0 (con la
// red). Con uno (C3, C6) los dos comparten el núcleo 0.
constexpr BaseType_t NUCLEO_MUESTREO = portNUM_PROCESSORS > 1;
constexpr BaseType_t NUCLEO_PROCESO = 0;

struct Muestra {
  int64_t t;           // µs
  float a[3], g[3];
};

QueueHandle_t cola;
TaskHandle_t tareaMuestreo;
bool simulada = false;
volatile uint32_t perdidas = 0, fallosBus = 0;
volatile int64_t peorIntervalo = 0;

static void IRAM_ATTR alarma() {
  BaseType_t d = pdFALSE;
  vTaskNotifyGiveFromISR(tareaMuestreo, &d);
  portYIELD_FROM_ISR(d);
}

static void muestreo(void*) {
  hw_timer_t* t = timerBegin(1000000);     // 1 tick = 1 µs
  timerAttachInterrupt(t, alarma);         // ISR en este núcleo
  timerAlarm(t, PERIODO_US, true, 0);
  int64_t previo = 0;
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    Muestra m;
    m.t = esp_timer_get_time();
    if (simulada) {                        // balanceo de 0,5 Hz
      float w = 2 * float(M_PI) * 0.5f;
      float f = 0.5f * sinf(w * m.t * 1e-6f);
      m.a[0] = 0; m.a[1] = sinf(f); m.a[2] = cosf(f);
      m.g[0] = degrees(0.5f * w * cosf(w * m.t * 1e-6f));
      m.g[1] = m.g[2] = 0;
    } else if (!mpu::leer(m.a, m.g)) {
      fallosBus++;
      continue;
    }
    if (previo && m.t - previo > peorIntervalo)
      peorIntervalo = m.t - previo;
    previo = m.t;
    if (xQueueSend(cola, &m, 0) != pdTRUE) perdidas++;
  }
}

static void proceso(void*) {
  imu::Complementario c(DT, 0.5f);
  imu::Kalman k(DT);
  imu::Madgwick md(DT, 0.1f);
  uint32_t n = 0, maxCola = 0;
  int64_t ocupado = 0, inicio = esp_timer_get_time();
  imu::Angulos ek{0, 0};
  for (;;) {
    Muestra m;
    xQueueReceive(cola, &m, portMAX_DELAY);
    uint32_t enCola = uxQueueMessagesWaiting(cola);
    if (enCola > maxCola) maxCola = enCola;
    int64_t t0 = esp_timer_get_time();
    c.paso(m.a, m.g);
    ek = k.paso(m.a, m.g);
    md.paso(m.a, m.g);
    ocupado += esp_timer_get_time() - t0;
    n++;
    int64_t ahora = esp_timer_get_time();
    if (ahora - inicio >= 1000000) {       // informe cada segundo
      Serial.printf("núcleos %d/%d  %lu muestras/s  perdidas %lu  "
                    "cola máx %lu  proceso %.1f µs  peor %lld µs  "
                    "alabeo %.1f°\n", NUCLEO_MUESTREO, NUCLEO_PROCESO,
                    (unsigned long)n, (unsigned long)perdidas,
                    (unsigned long)maxCola, float(ocupado) / n,
                    peorIntervalo, ek.alabeo);
      n = maxCola = 0;
      ocupado = 0;
      perdidas = 0;
      peorIntervalo = 0;
      inicio = ahora;
    }
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  Wire.setTimeOut(5);
  // filtro de 188 Hz y divisor 0: 1 kHz de salida
  simulada = !mpu::iniciar(1, 0);
  Serial.println(simulada ? "Sin MPU6050: datos simulados"
                          : "MPU6050 a 1 kHz");
  cola = xQueueCreate(64, sizeof(Muestra));
  xTaskCreatePinnedToCore(proceso, "proceso", 4096, nullptr, 5,
                          nullptr, NUCLEO_PROCESO);
  xTaskCreatePinnedToCore(muestreo, "muestreo", 4096, nullptr, 10,
                          &tareaMuestreo, NUCLEO_MUESTREO);
}

void loop() { vTaskDelay(pdMS_TO_TICKS(1000)); }
