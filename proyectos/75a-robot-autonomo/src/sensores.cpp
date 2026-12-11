// Tarea de sensores (núcleo 0, cada 33 ms): láser VL53L0X, radar
// LD2450 e INA219. El láser se lee solo si tiene una medida nueva; del
// radar se queda la persona más cercana dentro del pasillo del robot;
// el INA219 se lee por registros (tensión de la batería y corriente).
#include <VL53L0X.h>
#include <Wire.h>
#include "compartido.h"
#include "ld2450_trama.h"
#include "pines.h"

constexpr uint8_t DIR_INA219 = 0x40;
constexpr float SHUNT_OHM = 0.1f;        // la del módulo habitual
constexpr int16_t PASILLO_MM = 250;      // medio ancho vigilado

static VL53L0X tof;
static ld2450::Lector radar;
static bool hayTof = false;

static bool leerReg16(uint8_t reg, uint16_t& valor) {
  Wire.beginTransmission(DIR_INA219);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(DIR_INA219, (uint8_t)2) != 2) return false;
  valor = uint16_t(Wire.read() << 8);
  valor |= Wire.read();
  return true;
}

void iniciarSensores() {        // se llama desde setup(), con el bus
  tof.setBus(&Wire);
  tof.setTimeout(50);
  hayTof = tof.init();
  if (hayTof) {
    tof.setMeasurementTimingBudget(33000);   // 33 ms por medida
    tof.startContinuous();
  }
  Serial1.begin(256000, SERIAL_8N1, PIN_RADAR_RX, -1);
}

void tareaSensores(void*) {
  TickType_t ultimo = xTaskGetTickCount();
  float dObst = INFINITY, vBat = NAN, iBat = NAN;
  int32_t tObst = 0;
  for (;;) {
    vTaskDelayUntil(&ultimo, pdMS_TO_TICKS(33));
    const int64_t t0 = esp_timer_get_time();
    xSemaphoreTake(busI2C, portMAX_DELAY);
    if (hayTof && (tof.readReg(VL53L0X::RESULT_INTERRUPT_STATUS) & 7)) {
      const uint16_t mm = tof.readRangeContinuousMillimeters();
      if (!tof.timeoutOccurred()) {   // agotar el tiempo no es «libre»
        dObst = mm >= 8190 ? INFINITY : mm / 1000.0f;
        tObst = millis();
      }
    }
    uint16_t bus, shunt;
    if (leerReg16(0x02, bus) && leerReg16(0x01, shunt)) {
      vBat = (bus >> 3) * 0.004f;                 // LSB de 4 mV
      iBat = int16_t(shunt) * 10e-6f / SHUNT_OHM;  // LSB de 10 µV
    }
    xSemaphoreGive(busI2C);
    float dPersona = INFINITY;
    bool nueva = false;
    while (Serial1.available()) nueva |= radar.meter(Serial1.read());
    for (const ld2450::Blanco& b : radar.blancos) {
      if (b.valido && b.y > 0 && abs(b.x) < PASILLO_MM)
        dPersona = fminf(dPersona, sqrtf(float(b.x) * b.x +
                                         float(b.y) * b.y) / 1000.0f);
    }
    const uint32_t us = esp_timer_get_time() - t0;
    conCerrojo([&] {
      comp.dObst = dObst;
      comp.tObst = tObst;
      if (nueva) { comp.dPersona = dPersona; comp.tPersona = millis(); }
      comp.vBateria = vBat;
      comp.iBateria = iBat;
      maximo(comp.usSensores, us);
    });
  }
}
