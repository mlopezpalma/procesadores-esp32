// Hardware del robot de equilibrio, común a 30a y 30b: pines, motores,
// encoders, IMU y la tarea del lazo a 500 Hz fijada a un núcleo.
// La tarea lee el MPU6050, filtra el ángulo, mide la velocidad de las
// ruedas, ejecuta Equilibrio::paso() y deja una muestra cada 20 ms en
// una cola para la tarea de comunicaciones, sin esperar nunca.
#pragma once
#include <Arduino.h>
#include <Wire.h>
#include "encoder.h"
#include "equilibrio.h"
#include "mpu6050_crudo.h"
#include "puente_h.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_I1 = 18, PIN_I2 = 19, PIN_D1 = 25, PIN_D2 = 26;
constexpr int ENC_IA = 32, ENC_IB = 33, ENC_DA = 4, ENC_DB = 23;
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_I1 = 10, PIN_I2 = 11, PIN_D1 = 12, PIN_D2 = 13;
constexpr int ENC_IA = 1, ENC_IB = 0, ENC_DA = 4, ENC_DB = 5;
constexpr int PIN_SDA = 2, PIN_SCL = 3;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_I1 = 18, PIN_I2 = 19, PIN_D1 = 20, PIN_D2 = 21;
constexpr int ENC_IA = 6, ENC_IB = 7, ENC_DA = 2, ENC_DB = 3;
constexpr int PIN_SDA = 23, PIN_SCL = 22;
#else  // ESP32-S3
constexpr int PIN_I1 = 4, PIN_I2 = 5, PIN_D1 = 15, PIN_D2 = 16;
constexpr int ENC_IA = 6, ENC_IB = 7, ENC_DA = 17, ENC_DB = 18;
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#endif

constexpr uint32_t PERIODO_US = 2000;  // 500 Hz
constexpr float DT = PERIODO_US * 1e-6f;
constexpr int DIVISOR_VEL = 5;         // lazo de velocidad a 100 Hz
constexpr int VENTANA = 10;            // velocidad de ruedas en 20 ms
constexpr int CUENTAS_VUELTA = 1320;
constexpr float RADIO = 0.0325f, VIA = 0.150f;
constexpr float G = 9.81f;
constexpr float CAIDO = 0.61f;         // 35°: motores fuera
constexpr float REARME = 0.035f;       // 2°: vuelve a equilibrar
constexpr BaseType_t NUCLEO_LAZO = portNUM_PROCESSORS > 1 ? 1 : 0;

struct Muestra {          // telemetría (una cada 20 ms)
  uint32_t ms;
  float th, thRef, v, u;  // rad, rad, m/s, V
  uint16_t calculoUs;
};

struct Mando {            // lo que cambian las comunicaciones
  Ganancias g;
  float vRef = 0, wRef = 0, kGiro = 2.0f;  // m/s, rad/s, V·s/rad
  float tau = 0.5f;       // filtro complementario
};

portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
Mando mando;
QueueHandle_t colaTel;
TaskHandle_t tareaLazo = nullptr;
EncoderPcnt encI, encD;
PuenteH puenteI, puenteD;

void IRAM_ATTR ticLazo() {
  BaseType_t d = pdFALSE;
  vTaskNotifyGiveFromISR(tareaLazo, &d);
  portYIELD_FROM_ISR(d);
}

void iniciarHardware() {
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!mpu::iniciar(1, 0))  // filtro 188 Hz, 1 kHz de muestreo
    Serial.println("# MPU6050 no responde");
  encI.iniciar(ENC_IA, ENC_IB, 1000);
  encD.iniciar(ENC_DA, ENC_DB, 1000);
  puenteI.iniciar(PIN_I1, PIN_I2, 20000);
  puenteD.iniciar(PIN_D1, PIN_D2, 20000);
  colaTel = xQueueCreate(64, sizeof(Muestra));
}

void lazo(void*) {
  hw_timer_t* t = timerBegin(1000000);  // ISR en este núcleo
  timerAttachInterrupt(t, ticLazo);
  timerAlarm(t, PERIODO_US, true, 0);
  Complementario1 filtro;
  Equilibrio ctrl;
  int32_t histI[VENTANA + 1] = {}, histD[VENTANA + 1] = {};
  int k = 0, n = 0;
  bool activo = false;
  const float aRad = TWO_PI / (CUENTAS_VUELTA * VENTANA * DT);
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    const int64_t t0 = esp_timer_get_time();
    portENTER_CRITICAL(&cerrojo);
    const Mando m = mando;
    portEXIT_CRITICAL(&cerrojo);
    // 1. IMU: x hacia delante, z hacia arriba; el cabeceo es el eje y
    float a[3], g[3];
    if (!mpu::leer(a, g)) continue;  // fallo de bus: salta el periodo
    const float giro = g[1] * DEG_TO_RAD;
    filtro.tau = m.tau;
    const float th = filtro.paso(a[0] * G, a[2] * G, giro, DT);
    // 2. Ruedas: el encoder mide la rueda respecto al cuerpo (ψ); la
    //    velocidad sobre el suelo es r·(ψ̇ + θ̇)
    const int32_t cI = encI.cuentas(), cD = -encD.cuentas();
    histI[k] = cI;
    histD[k] = cD;
    k = (k + 1) % (VENTANA + 1);
    const float wI = (cI - histI[k]) * aRad;
    const float wD = (cD - histD[k]) * aRad;
    const float v = RADIO * ((wI + wD) / 2 + giro);
    const float w = RADIO * (wD - wI) / VIA;
    // 3. Caído: motores fuera hasta que lo vuelvan a poner derecho
    if (fabsf(th) > CAIDO) activo = false;
    if (!activo && fabsf(th) < REARME) {
      activo = true;
      ctrl.reiniciar();
    }
    float u = 0, du = 0;
    if (activo) {
      u = ctrl.paso(m.g, th, giro, v, m.vRef, DT, DIVISOR_VEL);
      du = m.kGiro * (m.wRef - w);  // giro: diferencia entre ruedas
    }
    puenteI.fijar((u - du) / ctrl.vBat);
    puenteD.fijar(-(u + du) / ctrl.vBat);  // motor derecho al revés
    // 4. Telemetría cada 10 periodos (50 Hz), sin esperar
    if (++n % 10 == 0) {
      const Muestra s = {millis(), th, ctrl.thRef(), v, u,
                         uint16_t(esp_timer_get_time() - t0)};
      xQueueSend(colaTel, &s, 0);
    }
  }
}

void arrancarLazo() {
  xTaskCreatePinnedToCore(lazo, "lazo", 4096, nullptr,
                          configMAX_PRIORITIES - 2, &tareaLazo,
                          NUCLEO_LAZO);
}
