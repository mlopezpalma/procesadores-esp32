// Capítulo 20, proyecto d — SCD40: CO₂ por absorción infrarroja.
// Medida periódica (un dato cada 5 s), compensación de presión y las
// dos calibraciones del sensor. Órdenes por el monitor serie:
//   p1013   presión ambiente en hPa (se puede dar midiendo)
//   c420    calibración forzada (FRC) a 420 ppm: el sensor debe
//           llevar 3 min midiendo en aire de concentración conocida
//   a0 / a1 desactiva o activa la autocalibración (ASC)
// Los cambios no se guardan en la EEPROM del sensor (no se llama a
// persistSettings): tras un corte de alimentación vuelven los de
// fábrica.
#include <Arduino.h>
#include <SensirionI2cScd4x.h>
#include <Wire.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#endif
constexpr uint32_t MIN_ANTES_FRC_MS = 3UL * 60 * 1000;

SensirionI2cScd4x scd;
uint32_t tArranque = 0;     // inicio de la medida periódica

void comprobar(int16_t err, const char *que) {
  if (err == 0) return;
  char msg[64];
  errorToString(err, msg, sizeof msg);
  Serial.printf("# %s: %s\n", que, msg);
}

void arrancar() {
  comprobar(scd.startPeriodicMeasurement(), "start");
  tArranque = millis();
}

void parar() {
  // El controlador espera dentro 500 ms: lo que tarda el sensor
  // en quedar en reposo y aceptar órdenes de configuración
  comprobar(scd.stopPeriodicMeasurement(), "stop");
}

void calibracionForzada(uint16_t ppm) {
  if (millis() - tArranque < MIN_ANTES_FRC_MS) {
    Serial.println("# FRC: espera a llevar 3 min midiendo");
    return;
  }
  parar();
  uint16_t correccion = 0;
  comprobar(scd.performForcedRecalibration(ppm, correccion), "FRC");
  if (correccion == 0xFFFF) Serial.println("# FRC fallida");
  else Serial.printf("# FRC: corrección %d ppm\n",
                     (int)correccion - 0x8000);
  arrancar();
}

void autocalibracion(uint16_t activa) {
  parar();
  comprobar(scd.setAutomaticSelfCalibrationEnabled(activa), "ASC");
  Serial.printf("# ASC %s\n", activa ? "activada" : "desactivada");
  arrancar();
}

void atenderOrdenes() {
  if (!Serial.available()) return;
  char c = Serial.read();
  long v = Serial.parseInt();
  if (c == 'p' && v >= 700 && v <= 1200)   // 70 000-120 000 Pa
    comprobar(scd.setAmbientPressure(v * 100), "presión");
  if (c == 'c' && v >= 400 && v <= 2000) calibracionForzada(v);
  if (c == 'a') autocalibracion(v ? 1 : 0);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  scd.begin(Wire, SCD40_I2C_ADDR_62);
  scd.wakeUp();
  parar();                 // por si seguía midiendo tras un reinicio
  scd.reinit();
  uint64_t serie = 0;
  comprobar(scd.getSerialNumber(serie), "número de serie");
  uint16_t asc = 0;
  comprobar(scd.getAutomaticSelfCalibrationEnabled(asc), "ASC");
  Serial.printf("SCD4x serie %llX, ASC %s\n",
                (unsigned long long)serie, asc ? "sí" : "no");
  arrancar();
  Serial.println("s,CO2_ppm,T_C,HR_pct");
}

void loop() {
  static uint32_t tSondeo = 0;
  atenderOrdenes();
  if (millis() - tSondeo < 1000) return;   // sondeo cada segundo
  tSondeo = millis();
  bool listo = false;
  comprobar(scd.getDataReadyStatus(listo), "listo");
  if (!listo) return;
  uint16_t co2 = 0;
  float t = 0, hr = 0;
  comprobar(scd.readMeasurement(co2, t, hr), "lectura");
  Serial.printf("%lu,%u,%.2f,%.1f\n",
                (unsigned long)((millis() - tArranque) / 1000), co2, t,
                hr);
}
