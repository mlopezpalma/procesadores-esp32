// Capítulo 20, proyecto h — Siete sensores ambientales, un bus I2C.
// BME280 (0x76), BME680 (0x77), SHT31 (0x44), AHT20 (0x38),
// SCD40 (0x62), BH1750 (0x23) y VEML7700 (0x10) cuelgan de los
// mismos SDA y SCL. Al arrancar, el programa busca cada dirección y
// solo usa los sensores que contestan. Cada 5 s imprime una línea
// CSV con las cinco temperaturas, las cinco humedades, la presión,
// el CO₂, la luz de los dos luxómetros y la resistencia de gas, y el
// tiempo que ha tardado el ciclo completo de lectura.
#include <Adafruit_AHTX0.h>
#include <Adafruit_BME280.h>
#include <Adafruit_BME680.h>
#include <Adafruit_SHT31.h>
#include <Adafruit_VEML7700.h>
#include <Arduino.h>
#include <BH1750.h>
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
constexpr uint32_t FREC_I2C = 100000;   // 100 kHz: siete módulos
constexpr uint32_t PERIODO_MS = 5000;   // el del SCD40

// Mapa de direcciones del bus: ninguna se repite
enum Sensor { BME280, BME680, SHT31, AHT20, SCD40, BH, VEML, N_SENS };
constexpr uint8_t DIR[N_SENS] = {0x76, 0x77, 0x44, 0x38,
                                 0x62, 0x23, 0x10};
const char *NOMBRE[N_SENS] = {"BME280", "BME680", "SHT31", "AHT20",
                              "SCD40", "BH1750", "VEML7700"};
bool hay[N_SENS];

Adafruit_BME280 bme280;
Adafruit_BME680 bme680;
Adafruit_SHT31 sht31;
Adafruit_AHTX0 aht20;
SensirionI2cScd4x scd40;
BH1750 bh;
Adafruit_VEML7700 veml;

bool contesta(uint8_t dir) {            // START, dirección, STOP
  Wire.beginTransmission(dir);
  return Wire.endTransmission() == 0;
}

void iniciarSensores() {
  for (int s = 0; s < N_SENS; s++) {
    hay[s] = contesta(DIR[s]);
    Serial.printf("  0x%02X %-8s %s\n", DIR[s], NOMBRE[s],
                  hay[s] ? "sí" : "--");
  }
  if (hay[BME280]) hay[BME280] = bme280.begin(DIR[BME280], &Wire);
  if (hay[BME280])   // forzado y x1: no se calienta (proyecto 20b)
    bme280.setSampling(Adafruit_BME280::MODE_FORCED,
                       Adafruit_BME280::SAMPLING_X1,
                       Adafruit_BME280::SAMPLING_X1,
                       Adafruit_BME280::SAMPLING_X1);
  if (hay[BME680]) {
    hay[BME680] = bme680.begin(DIR[BME680]);
    bme680.setGasHeater(300, 100);      // 300 °C durante 100 ms
  }
  if (hay[SHT31]) hay[SHT31] = sht31.begin(DIR[SHT31]);
  if (hay[AHT20]) hay[AHT20] = aht20.begin(&Wire);
  if (hay[BH]) hay[BH] = bh.begin(BH1750::CONTINUOUS_HIGH_RES_MODE,
                                  DIR[BH], &Wire);
  if (hay[VEML]) hay[VEML] = veml.begin(&Wire);
  if (hay[SCD40]) {
    scd40.begin(Wire, DIR[SCD40]);
    scd40.wakeUp();
    scd40.stopPeriodicMeasurement();    // por si ya estaba midiendo
    hay[SCD40] = scd40.startPeriodicMeasurement() == 0;
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, FREC_I2C);
  Wire.setTimeOut(50);
  Serial.println("Sensores en el bus:");
  iniciarSensores();
  Serial.println("ms,T280,T680,TSHT,TAHT,TSCD,HR280,HR680,HRSHT,"
                 "HRAHT,HRSCD,p_hPa,CO2_ppm,lxBH,lxVEML,gas_kohm,"
                 "ciclo_ms");
}

void loop() {
  static uint32_t tAnterior = 0;
  if (millis() - tAnterior < PERIODO_MS) return;
  tAnterior = millis();
  uint32_t t0 = micros();
  float t[5], h[5], p = NAN, lxBh = NAN, lxVeml = NAN, gas = NAN;
  for (int i = 0; i < 5; i++) t[i] = h[i] = NAN;
  uint16_t co2 = 0;

  if (hay[BME280] && bme280.takeForcedMeasurement()) {
    t[0] = bme280.readTemperature();
    h[0] = bme280.readHumidity();
    p = bme280.readPressure() / 100.0f;
  }
  if (hay[BME680] && bme680.performReading()) {  // bloquea ~0,2 s
    t[1] = bme680.temperature;
    h[1] = bme680.humidity;
    gas = bme680.gas_resistance / 1000.0f;
  }
  if (hay[SHT31]) sht31.readBoth(&t[2], &h[2]);
  if (hay[AHT20]) {
    sensors_event_t eh, et;
    if (aht20.getEvent(&eh, &et)) {
      t[3] = et.temperature;
      h[3] = eh.relative_humidity;
    }
  }
  bool listo = false;
  if (hay[SCD40] && scd40.getDataReadyStatus(listo) == 0 && listo)
    scd40.readMeasurement(co2, t[4], h[4]);
  if (hay[BH]) lxBh = bh.readLightLevel();
  if (hay[VEML]) lxVeml = veml.readLux(VEML_LUX_NORMAL);
  uint32_t ciclo = micros() - t0;

  Serial.printf("%lu", (unsigned long)tAnterior);
  for (float v : t) Serial.printf(",%.2f", v);
  for (float v : h) Serial.printf(",%.1f", v);
  Serial.printf(",%.2f,%u,%.1f,%.2f,%.1f,%.1f\n", p, co2, lxBh,
                lxVeml, gas, ciclo / 1000.0f);
}
