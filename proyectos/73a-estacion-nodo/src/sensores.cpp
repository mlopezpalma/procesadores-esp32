// Sensores de la estación 73a. Lo explicado en el capítulo de
// sensores ambientales no se repite: aquí solo cambia el modo de
// cada uno para gastar lo mínimo con el procesador dormido.
#include "sensores.h"

#include <Adafruit_BME280.h>
#include <BH1750.h>
#include <SensirionI2cScd4x.h>
#include <Wire.h>

#include "config.h"
#include "pines.h"
#include "rtc.h"

static Adafruit_BME280 bme;
static BH1750 bh(DIR_BH1750);
static SensirionI2cScd4x scd;
static bool hayBme = false, hayBh = false;

void sensores::iniciar(bool primeraVez) {
  Wire.begin(I2C_SDA, I2C_SCL, 100000);
  Wire.setTimeOut(50);
  hayBme = bme.begin(DIR_BME280, &Wire);
  if (hayBme)                    // forzado ×1: una medida y reposo
    bme.setSampling(Adafruit_BME280::MODE_FORCED,
                    Adafruit_BME280::SAMPLING_X1,
                    Adafruit_BME280::SAMPLING_X1,
                    Adafruit_BME280::SAMPLING_X1,
                    Adafruit_BME280::FILTER_OFF);
  scd.begin(Wire, DIR_SCD4X);
  if (primeraVez) {              // tras un corte o un reinicio
    scd.wakeUp();
    scd.stopPeriodicMeasurement();   // por si estaba midiendo
    SCD4xSensorVariant v;
    rtc.scd41 = scd.getSensorVariant(v) == 0 &&
                v == SCD4X_SENSOR_VARIANT_SCD41;
    if (!rtc.scd41)              // el SCD40 no tiene disparo único
      scd.startLowPowerPeriodicMeasurement();   // 3,2 mA
    rtc.co2Pedido = false;
    rtc.disparos = 0;
  }
}

void sensores::lanzar() {
  // BH1750: una sola medida y se apaga solo (0,01 µA)
  hayBh = bh.begin(BH1750::ONE_TIME_HIGH_RES_MODE, DIR_BH1750, &Wire);
  if (hayBh) hayBh = bh.setMTreg(BH1750_MTREG);
}

static float leerBateria() {
  uint32_t mv = 0;
  for (int i = 0; i < 8; i++) mv += analogReadMilliVolts(PIN_VBAT);
  return mv / 8.0f / 1000.0f * DIVISOR_VBAT;
}

Lectura sensores::leer() {
  Lectura l;
  if (hayBme && bme.takeForcedMeasurement()) {   // ≈ 10 ms
    l.t = bme.readTemperature();
    l.hr = bme.readHumidity();
    l.p = bme.readPressure() / 100.0f;
  }
  if (hayBh) {
    while (!bh.measurementReady(true)) delay(5);  // 54 ms con MTreg 31
    float lx = bh.readLightLevel();
    if (lx >= 0) l.lux = lx;
  }
  bool listo = false;   // CO₂ del disparo del ciclo anterior
  if ((rtc.co2Pedido || !rtc.scd41) &&
      scd.getDataReadyStatus(listo) == 0 && listo) {
    uint16_t co2;
    float tScd, hrScd;
    // el primer disparo tras un corte no vale (hoja, apartado 3.10)
    if (scd.readMeasurement(co2, tScd, hrScd) == 0 && co2 > 0 &&
        (rtc.disparos > 1 || !rtc.scd41))
      l.co2 = co2;
  }
  l.vbat = leerBateria();
  return l;
}

void sensores::pedirCo2(const Lectura& l) {
  if (!rtc.scd41) return;        // el SCD40 mide por su cuenta
  if (!isnan(l.p))               // compensa la presión
    scd.setAmbientPressure((uint32_t)(l.p * 100));
  // measure_single_shot (0x219D) sin esperar: la biblioteca 1.1.0
  // bloquea 5 s; el sensor termina mientras el ESP32 duerme.
  Wire.beginTransmission(DIR_SCD4X);
  Wire.write(0x21);
  Wire.write(0x9D);
  rtc.co2Pedido = Wire.endTransmission() == 0;
  if (rtc.co2Pedido) rtc.disparos++;
}
