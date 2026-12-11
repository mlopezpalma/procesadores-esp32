// Tarea de control (núcleo 1, 200 Hz): encoders, PI de cada rueda y
// odometría, como el 29a, más la IMU: inclinación (para el fallo de
// vuelco) y giro medido (para ver si las ruedas patinan). Si el
// comportamiento deja de dar señales de vida, para los motores.
#include "compartido.h"
#include "encoder.h"
#include "mpu6050_crudo.h"
#include "pid.h"
#include "pines.h"
#include "puente_h.h"

constexpr uint32_t PERIODO_US = 5000;  // 200 Hz
constexpr float DT = PERIODO_US * 1e-6f;
constexpr int VENTANA = 4;             // velocidad sobre 20 ms
constexpr float V_BUS = 11.1f;         // batería de 3 celdas
constexpr int SIN_LATIDO = 20;         // 100 ms sin comportamiento

TaskHandle_t manejadorControl = nullptr;

static void IRAM_ATTR tic() {
  BaseType_t d = pdFALSE;
  vTaskNotifyGiveFromISR(manejadorControl, &d);
  portYIELD_FROM_ISR(d);
}

// Lee la IMU solo si el bus está libre: el control no espera a nadie.
static bool leerImu(float& inclinacion, float& wGiro) {
  float a[3], g[3];
  if (xSemaphoreTake(busI2C, 0) != pdTRUE) return false;
  const bool ok = mpu::leer(a, g);
  xSemaphoreGive(busI2C);
  if (!ok) return false;
  const float modulo = sqrtf(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]);
  const float incl = degrees(acosf(constrain(a[2] / modulo, -1, 1)));
  inclinacion += 0.05f * (incl - inclinacion);  // paso bajo, τ ≈ 0,1 s
  wGiro = radians(g[2]);
  return true;
}

void tareaControl(void*) {
  EncoderPcnt encI, encD;
  PuenteH puenteI, puenteD;
  encI.iniciar(ENC_IA, ENC_IB, 1000);
  encD.iniciar(ENC_DA, ENC_DB, 1000);
  puenteI.iniciar(PIN_I1, PIN_I2, 20000);
  puenteD.iniciar(PIN_D1, PIN_D2, 20000);
  hw_timer_t* t = timerBegin(1000000);   // la ISR, en este núcleo
  timerAttachInterrupt(t, tic);
  timerAlarm(t, PERIODO_US, true, 0);
  Pid pidI, pidD;
  for (Pid* p : {&pidI, &pidD}) {         // sintonía del 29a
    p->kp = 0.4f; p->ki = 15; p->dt = DT;
    p->uMin = -V_BUS; p->uMax = V_BUS;
  }
  Diferencial rb;
  Odometria odo;
  odo.rb = rb;
  int32_t histI[VENTANA + 1] = {}, histD[VENTANA + 1] = {};
  int32_t prevI = 0, prevD = 0, k = 0;
  uint32_t latidoPrevio = 0, sinLatido = 0;
  float inclinacion = 0, wGiro = 0;
  const float aRad = TWO_PI / (rb.cuentasVuelta * VENTANA * DT);
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    const int64_t t0 = esp_timer_get_time();
    const int32_t cI = encI.cuentas(), cD = -encD.cuentas();  // espejo
    histI[k] = cI;
    histD[k] = cD;
    k = (k + 1) % (VENTANA + 1);
    const float wI = (cI - histI[k]) * aRad;
    const float wD = (cD - histD[k]) * aRad;
    odo.actualizar(cI - prevI, cD - prevD);
    prevI = cI;
    prevD = cD;
    leerImu(inclinacion, wGiro);
    float v, w;
    uint32_t latido;
    conCerrojo([&] {
      v = comp.vRef;
      w = comp.wRef;
      latido = comp.latido;
    });
    sinLatido = latido == latidoPrevio ? sinLatido + 1 : 0;
    latidoPrevio = latido;
    if (sinLatido > SIN_LATIDO) v = w = 0;   // comportamiento colgado
    limitarRuedas(rb, v, w);
    float refI, refD;
    ruedasDesdeCuerpo(rb, v, w, refI, refD);
    if (v == 0 && w == 0) {                 // parado de verdad: sin PI
      pidI.reiniciar();
      pidD.reiniciar();
      puenteI.fijar(0);
      puenteD.fijar(0);
    } else {
      puenteI.fijar(pidI.actualizar(refI, wI) / V_BUS);
      puenteD.fijar(-pidD.actualizar(refD, wD) / V_BUS);
    }
    const uint32_t us = esp_timer_get_time() - t0;
    conCerrojo([&] {
      comp.pose = odo.pose;
      comp.v = rb.radio * (wD + wI) / 2;
      comp.w = rb.radio * (wD - wI) / rb.via;
      comp.inclinacion = inclinacion;
      comp.wGiro = wGiro;
      maximo(comp.usControl, us);
    });
  }
}
