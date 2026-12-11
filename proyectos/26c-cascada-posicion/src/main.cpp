// Capítulo 26 — Control de posición en cascada: posición (P, 200 Hz)
// → velocidad (PI, 1 kHz) → tensión limitada para que la corriente no
// pase de I_MAX. El INA219 mide la corriente real desde la otra tarea
// y, si pasa de I_DISPARO, el lazo deja el motor en rueda libre.
// Órdenes: «p 90» (posición en grados), «e 90» (escalón registrado),
// «x 0» (rearma tras un disparo).
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_INA219.h>
#include <esp_timer.h>
#include "encoder.h"
#include "pid.h"
#include "puente_h.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_IN1 = 18, PIN_IN2 = 19, PIN_A = 32, PIN_B = 33;
constexpr int PIN_SDA = 21, PIN_SCL = 22;  // INA219
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_IN1 = 10, PIN_IN2 = 11, PIN_A = 1, PIN_B = 0;
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_IN1 = 18, PIN_IN2 = 19, PIN_A = 6, PIN_B = 7;
constexpr int PIN_SDA = 23, PIN_SCL = 22;
#else  // ESP32-S3
constexpr int PIN_IN1 = 4, PIN_IN2 = 5, PIN_A = 6, PIN_B = 7;
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#endif

// Motor de ejemplo (hipótesis del libro: mide los tuyos, cap. 25).
constexpr int CUENTAS_VUELTA = 1320;   // 11 × 4 × 30
constexpr float REDUCTORA = 30;
constexpr float K_MOTOR = 0.02f;       // V·s/rad = N·m/A
constexpr float R_MOTOR = 2.0f;        // Ω
constexpr float V_BUS = 12.0f;         // V
constexpr float I_MAX = 2.0f;          // A, límite del lazo
constexpr float I_DISPARO = 3.0f;      // A, protección por INA219
constexpr uint32_t PERIODO_US = 1000;  // lazo de velocidad, 1 kHz
constexpr float DT = PERIODO_US * 1e-6f;
constexpr int DIV_POSICION = 5;        // posición cada 5 ms (200 Hz)
constexpr int VENTANA = 10;            // velocidad sobre 10 ms
constexpr float W_MAX = 15.0f;         // rad/s, límite de velocidad
constexpr int MUESTRAS = 1500, ANTES = 100;
constexpr BaseType_t NUCLEO_LAZO = portNUM_PROCESSORS > 1 ? 1 : 0;

struct Muestra { uint16_t n; float ref, pos, w, u, i; };

portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
float refGrados = 0, escalonGrados = NAN;  // consigna
volatile float corriente = 0;              // A, del INA219
volatile bool disparo = false;             // sobrecorriente
QueueHandle_t cola;
TaskHandle_t tareaLazo = nullptr;
EncoderPcnt encoder;
PuenteH puente;
Adafruit_INA219 ina;

void IRAM_ATTR tic() {
  BaseType_t despertar = pdFALSE;
  vTaskNotifyGiveFromISR(tareaLazo, &despertar);
  portYIELD_FROM_ISR(despertar);
}

void lazo(void*) {
  hw_timer_t* t = timerBegin(1000000);
  timerAttachInterrupt(t, tic);
  timerAlarm(t, PERIODO_US, true, 0);
  Pid pos;  // posición (rad) → velocidad (rad/s)
  pos.kp = 20; pos.dt = DT * DIV_POSICION;
  pos.uMin = -W_MAX; pos.uMax = W_MAX;
  Pid vel;  // velocidad (rad/s) → tensión (V)
  vel.kp = 0.6f; vel.ki = 40; vel.dt = DT;
  int historia[VENTANA + 1] = {};
  int k = 0, tick = 0, n = -1;
  float refW = 0, refEsc = 0;
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    const int c = encoder.cuentas();
    historia[k] = c;
    k = (k + 1) % (VENTANA + 1);
    const float w = (c - historia[k]) * TWO_PI /
                    (CUENTAS_VUELTA * VENTANA * DT);
    const float posicion = c * TWO_PI / CUENTAS_VUELTA;  // rad
    portENTER_CRITICAL(&cerrojo);
    float ref = refGrados;
    if (!isnan(escalonGrados)) { n = 0; refEsc = escalonGrados; }
    escalonGrados = NAN;
    portEXIT_CRITICAL(&cerrojo);
    if (n >= 0) ref = n < ANTES ? 0 : refEsc;
    // Lazo exterior, uno de cada DIV_POSICION periodos.
    if (tick++ % DIV_POSICION == 0)
      refW = pos.actualizar(radians(ref), posicion);
    // Límite de corriente con el modelo: |u − k·ω_motor| ≤ R·I_MAX.
    const float fcem = K_MOTOR * w * REDUCTORA;
    vel.uMin = fmaxf(-V_BUS, fcem - R_MOTOR * I_MAX);
    vel.uMax = fminf(V_BUS, fcem + R_MOTOR * I_MAX);
    const float u = vel.actualizar(refW, w);
    if (disparo) { puente.ruedaLibre(); vel.reiniciar(); }
    else puente.fijar(u / V_BUS);
    if (n >= 0) {
      Muestra m = {uint16_t(n), ref, degrees(posicion), w, u,
                   corriente};
      xQueueSend(cola, &m, 0);
      if (++n == MUESTRAS) {
        n = -1;
        portENTER_CRITICAL(&cerrojo);
        refGrados = refEsc;
        portEXIT_CRITICAL(&cerrojo);
      }
    }
  }
}

void orden(const String& linea) {
  const int esp = linea.indexOf(' ');
  if (esp < 0) return;
  const char c = linea.charAt(0);
  const float v = linea.substring(esp + 1).toFloat();
  portENTER_CRITICAL(&cerrojo);
  if (c == 'p') refGrados = v;
  else if (c == 'e') escalonGrados = v;
  portEXIT_CRITICAL(&cerrojo);
  if (c == 'x') disparo = false;
  if (c == 'e') {
    Serial.printf("# escalon %.1f grados, kp_pos=20, kp=0.6, ki=40, "
                  "I_MAX=%.1f A\n", v, I_MAX);
    Serial.println("n,ref_grados,pos_grados,w,u,i");
  }
}

// Núcleo 0: órdenes, corriente del INA219 cada 2 ms y telemetría.
void comunicaciones(void*) {
  String linea;
  Muestra m;
  TickType_t ultimo = xTaskGetTickCount();
  for (;;) {
    while (Serial.available()) {
      const char ch = Serial.read();
      if (ch == '\n') { linea.trim(); orden(linea); linea = ""; }
      else linea += ch;
    }
    corriente = ina.getCurrent_mA() * 1e-3f;
    if (fabsf(corriente) > I_DISPARO && !disparo) {
      disparo = true;
      Serial.printf("# DISPARO: %.2f A\n", corriente);
    }
    while (xQueueReceive(cola, &m, 0) == pdTRUE) {
      Serial.printf("%u,%.2f,%.2f,%.3f,%.2f,%.3f\n", m.n, m.ref,
                    m.pos, m.w, m.u, m.i);
      if (m.n == MUESTRAS - 1) Serial.println("# fin");
    }
    vTaskDelayUntil(&ultimo, pdMS_TO_TICKS(2));
  }
}

void setup() {
  Serial.begin(921600);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!ina.begin(&Wire)) Serial.println("# INA219 no responde");
  encoder.iniciar(PIN_A, PIN_B, 1000);
  puente.iniciar(PIN_IN1, PIN_IN2, 20000);
  cola = xQueueCreate(512, sizeof(Muestra));
  xTaskCreatePinnedToCore(comunicaciones, "com", 4096, nullptr, 5,
                          nullptr, 0);
  xTaskCreatePinnedToCore(lazo, "lazo", 4096, nullptr,
                          configMAX_PRIORITIES - 2, &tareaLazo,
                          NUCLEO_LAZO);
}

void loop() { vTaskDelete(nullptr); }
