// Capítulo 72b — p18 corregido: estación de tinta electrónica de
// 2,9" GDEY029T94 (SSD1680) con BME280 en un ESP32-C3. Cada 10 min:
// despierta, mide, refresca (completo al arrancar y cada 6 veces,
// parcial las demás), apaga el panel y duerme.
// Las líneas «CORREGIDO» son los cambios respecto a ia-original/.
#include <Arduino.h>
#include <Adafruit_BME280.h>
#include <GxEPD2_BW.h>
#include <SPI.h>
#include <Wire.h>
#include <driver/gpio.h>
#include <esp_sleep.h>

// Pines de la pantalla (SPI) y del BME280 (I2C).
constexpr int PIN_SCK = 4, PIN_MOSI = 6, PIN_CS = 7;
constexpr int PIN_DC = 5, PIN_RST = 10, PIN_BUSY = 3;
constexpr int PIN_SDA = 0, PIN_SCL = 1;

constexpr uint64_t PERIODO_SUENO_US = 10ULL * 60ULL * 1000000ULL;
constexpr int CICLO_COMPLETO = 6;

RTC_DATA_ATTR uint32_t despertares = 0;

// CORREGIDO: la clase del GDEY029T94 es GxEPD2_290_GDEY029T94 (ver
// GxEPD2_display_selection.h de los ejemplos de GxEPD2). La que
// sugiere el compilador, GxEPD2_290_T94, es la del GDEM029T94.
GxEPD2_BW<GxEPD2_290_GDEY029T94, GxEPD2_290_GDEY029T94::HEIGHT>
    pantalla(GxEPD2_290_GDEY029T94(PIN_CS, PIN_DC, PIN_RST, PIN_BUSY));
Adafruit_BME280 bme;

void dibujar(float t, float h, bool completo) {
  // CORREGIDO: el original pedía siempre la ventana completa y no
  // hacía nunca el refresco parcial que pedía el enunciado.
  if (completo) {
    pantalla.setFullWindow();
  } else {
    pantalla.setPartialWindow(0, 0, pantalla.width(),
                              pantalla.height());
  }
  pantalla.setRotation(1);
  pantalla.setTextColor(GxEPD_BLACK);
  pantalla.setTextSize(2);
  pantalla.firstPage();
  do {
    pantalla.fillScreen(GxEPD_WHITE);
    pantalla.setCursor(10, 30);
    pantalla.printf("T: %.1f C", t);
    pantalla.setCursor(10, 70);
    pantalla.printf("H: %.1f %%", h);
  } while (pantalla.nextPage());
}

void setup() {
  // CORREGIDO: al despertar, RST y CS siguen retenidos por
  // gpio_hold_en(); hay que soltarlos antes de usarlos. El original
  // los retenía al arrancar, y la pantalla no recibía nada.
  gpio_hold_dis((gpio_num_t)PIN_RST);
  gpio_hold_dis((gpio_num_t)PIN_CS);

  float t = NAN, h = NAN;
  Wire.begin(PIN_SDA, PIN_SCL);
  if (bme.begin(0x76, &Wire)) {
    bme.setSampling(Adafruit_BME280::MODE_FORCED,
                    Adafruit_BME280::SAMPLING_X1,
                    Adafruit_BME280::SAMPLING_X1,
                    Adafruit_BME280::SAMPLING_X1,
                    Adafruit_BME280::FILTER_OFF);
    bme.takeForcedMeasurement();
    t = bme.readTemperature();
    h = bme.readHumidity();
  }

  despertares++;
  bool completo = despertares == 1 || despertares % CICLO_COMPLETO == 0;

  // CORREGIDO: GxEPD2 llama a SPI.begin() con los pines por defecto
  // del C3, y su MISO por defecto es GPIO5, que aquí es DC. Se abre
  // antes el bus con los pines buenos y sin MISO; la segunda llamada
  // de la biblioteca no hace nada.
  SPI.begin(PIN_SCK, -1, PIN_MOSI, PIN_CS);
  pantalla.init(115200, completo, 2, false);
  dibujar(t, h, completo);
  pantalla.powerOff();  // apaga el panel; la imagen se queda

  // CORREGIDO: retener RST y CS solo ahora, justo antes de dormir.
  gpio_hold_en((gpio_num_t)PIN_RST);
  gpio_hold_en((gpio_num_t)PIN_CS);
  gpio_deep_sleep_hold_en();
  esp_sleep_enable_timer_wakeup(PERIODO_SUENO_US);
  esp_deep_sleep_start();
}

void loop() {}  // no se llega: la placa duerme al final de setup()
