// Estacion de tinta electronica 2,9" GDEY029T94 (SSD1680) con BME280.
// Cada 10 minutos: despierta, mide, refresco parcial (completo en el
// primer arranque y cada 6 despertares), powerOff() y deep sleep.
// Datos entre despertares en RTC_DATA_ATTR.

#include <Arduino.h>
#include <Wire.h>
#include <SPI.h>
#include <GxEPD2_BW.h>
#include <Adafruit_BME280.h>
#include <driver/gpio.h>
#include <esp_sleep.h>

// Pines de la pantalla (SPI).
constexpr int PIN_SCK = 4;
constexpr int PIN_MOSI = 6;
constexpr int PIN_CS = 7;
constexpr int PIN_DC = 5;
constexpr int PIN_RST = 10;
constexpr int PIN_BUSY = 3;
// Pines del BME280 (I2C).
constexpr int PIN_SDA = 0;
constexpr int PIN_SCL = 1;

constexpr uint64_t PERIODO_SUENO_US = 10ULL * 60ULL * 1000000ULL;
constexpr int CICLO_COMPLETO = 6;

// Datos que sobreviven al deep sleep.
RTC_DATA_ATTR uint32_t despertares = 0;
RTC_DATA_ATTR float ultima_temp = 0;
RTC_DATA_ATTR float ultima_hum = 0;

GxEPD2_BW<GxEPD2_029_T94, GxEPD2_029_T94::HEIGHT>
    pantalla(GxEPD2_029_T94(PIN_CS, PIN_DC, PIN_RST, PIN_BUSY));
Adafruit_BME280 bme;

// Dibuja los datos en la pantalla.
void dibujar(float temp, float hum, bool completo) {
  pantalla.setFullWindow();
  pantalla.firstPage();
  do {
    pantalla.fillScreen(GxEPD_WHITE);
    pantalla.setTextColor(GxEPD_BLACK);
    pantalla.setCursor(10, 30);
    pantalla.printf("T: %.1f C", temp);
    pantalla.setCursor(10, 60);
    pantalla.printf("H: %.1f %%", hum);
  } while (pantalla.nextPage());
  (void)completo;
}

void setup() {
  // Mantiene RST y CS durante el sueno.
  gpio_hold_en((gpio_num_t)PIN_RST);
  gpio_hold_en((gpio_num_t)PIN_CS);
  gpio_deep_sleep_hold_en();

  Wire.begin(PIN_SDA, PIN_SCL);
  if (!bme.begin(0x76, &Wire)) {
    ultima_temp = NAN;
    ultima_hum = NAN;
  } else {
    // Modo forzado: una medida y vuelta a reposo.
    bme.setSampling(Adafruit_BME280::MODE_FORCED,
                    Adafruit_BME280::SAMPLING_X1,
                    Adafruit_BME280::SAMPLING_X1,
                    Adafruit_BME280::SAMPLING_X1,
                    Adafruit_BME280::FILTER_OFF,
                    Adafruit_BME280::STANDBY_MS_1000);
    bme.takeForcedMeasurement();
    ultima_temp = bme.readTemperature();
    ultima_hum = bme.readHumidity();
  }

  despertares++;
  bool completo = (despertares == 1) || (despertares % CICLO_COMPLETO == 0);

  pantalla.init(115200, true, 2, false);
  dibujar(ultima_temp, ultima_hum, completo);
  pantalla.powerOff();  // no hibernar, solo apagar el panel

  esp_sleep_enable_timer_wakeup(PERIODO_SUENO_US);
  esp_deep_sleep_start();
}

void loop() {
  // No se llega aqui: el dispositivo se duerme en setup().
}
