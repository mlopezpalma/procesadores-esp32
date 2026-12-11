// Capítulo 77, proyecto 77a: nodo del registrador con IA.
// Cada PERIODO_S despierta del deep sleep y hace, en este orden:
//   1. enciende el acelerómetro del ICM-42688-P (sin giróscopo) a
//      1 kHz y junta N_VENT ventanas de 256 muestras (≈ 1 s);
//   2. las analiza con el autocodificador del capítulo 69;
//   3. duerme el sensor y decide si hay algo que contar;
//   4. solo entonces enciende la radio y envía 20 bytes;
//   5. vuelve a dormir. El estado vive en la memoria RTC.
#include <Arduino.h>
#include <ICM42688.h>
#include <Wire.h>
#include "esp_sleep.h"
#include "analisis.h"
#include "decision_nodo.h"
#include "pines.h"
#include "radio.h"

using namespace registrador;

constexpr uint32_t PERIODO_S = 60;
constexpr int N_VENT = 4;                // 4 × 256 ms ≈ 1 s
constexpr uint8_t PWR_MGMT0 = 0x4E;      // registro del ICM-42688-P
constexpr uint8_t ACEL_LN = 0x03, APAGADO = 0x00;

RTC_DATA_ATTR EstadoNodo nodo;
RTC_DATA_ATTR uint8_t canal = 0;
RTC_DATA_ATTR uint16_t activoAnterior = 0;
static ICM42688 icm(Wire, 0x68);
static TaskHandle_t yo;
static float x[N_VENTANA];

static void IRAM_ATTR datoListo() {
  BaseType_t d = pdFALSE;
  vTaskNotifyGiveFromISR(yo, &d);
  portYIELD_FROM_ISR(d);
}

// Escribe un registro del banco 0 (begin() deja el banco 0 elegido).
static void registro(uint8_t r, uint8_t v) {
  Wire.beginTransmission(0x68);
  Wire.write(r);
  Wire.write(v);
  Wire.endTransmission();
}

static Medida medir() {
  Medida m = {};
  if (icm.begin() < 0) return m;         // sin sensor: 0 ventanas
  registro(PWR_MGMT0, ACEL_LN);          // 0,28 mA en vez de 0,88
  icm.setAccelFS(ICM42688::gpm4);
  icm.setAccelODR(ICM42688::odr1k);
  icm.enableDataReadyInterrupt();
  yo = xTaskGetCurrentTaskHandle();
  attachInterrupt(PIN_INT1, datoListo, RISING);
  for (int v = 0; v < N_VENT; v++) {
    int i = 0;
    while (i < N_VENTANA) {
      if (!ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(50))) break;
      icm.getAGT();
      x[i++] = icm.accZ();               // en g
    }
    if (i < N_VENTANA) break;            // INT1 no llega
    const Ventana r = analizar(x);
    m.ventanas++;
    m.fueraEspectro += r.error > umbral_error;
    m.fueraNivel += r.rms > umbral_rms;
    m.errorMax = fmaxf(m.errorMax, r.error);
    m.rmsMax = fmaxf(m.rmsMax, r.rms);
  }
  detachInterrupt(PIN_INT1);
  registro(PWR_MGMT0, APAGADO);          // 7,5 µA dormido
  return m;
}

void setup() {
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  pinMode(PIN_INT1, INPUT);
  Medida m = medir();
  m.bateriaMv = uint16_t(DIVISOR_BATERIA *
                         analogReadMilliVolts(PIN_BATERIA));
  m.activoMs = activoAnterior;
  if (despertar(nodo, m)) {
    const bool ack = radio::enviar((const uint8_t*)&nodo.ev,
                                   sizeof nodo.ev, canal);
    confirmar(nodo, ack);
  }
  activoAnterior = uint16_t(millis());   // desde el arranque
  esp_sleep_enable_timer_wakeup(uint64_t(PERIODO_S) * 1000000ULL);
  esp_deep_sleep_start();
}

void loop() {}
