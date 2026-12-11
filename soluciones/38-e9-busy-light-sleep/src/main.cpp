// Ejercicio 38.9 — 38b esperando el BUSY del panel en light sleep.
// Capítulo 38 — Estación con tinta electrónica y deep sleep: cada
// 10 min se despierta, lee el BME280 (o simula si no lo hay),
// actualiza la pantalla y vuelve a dormir. La imagen se queda sin
// consumir. Lo que debe sobrevivir al sueño va en la RTC.
#include <Arduino.h>
#include <SPI.h>
#include <Wire.h>
#include <Adafruit_BME280.h>
#include <GxEPD2_BW.h>
#include <Fonts/FreeSansBold18pt7b.h>
#include <Fonts/FreeSans9pt7b.h>
#include <driver/gpio.h>
#include <esp_sleep.h>
#include "pines_epd.h"

constexpr uint64_t PERIODO_US = 10ULL * 60 * 1000000;  // 10 min
constexpr int COMPLETO_CADA = 6;     // 1 completo + 5 parciales
constexpr bool HIBERNAR_PANEL = false;  // true: 1 µA, sin parcial
constexpr int HISTORIA = 36;         // 6 h de valores

RTC_DATA_ATTR uint32_t despertares = 0;
RTC_DATA_ATTR float historia[HISTORIA];
RTC_DATA_ATTR float tMin = 99, tMax = -99;

GxEPD2_BW<GxEPD2_290_GDEY029T94, GxEPD2_290_GDEY029T94::HEIGHT>
    epd(GxEPD2_290_GDEY029T94(EPD_CS, EPD_DC, EPD_RST, EPD_BUSY));
Adafruit_BME280 bme;

// GxEPD2 llama a esta función en cada vuelta de su espera del BUSY
// (alto mientras el SSD1680 trabaja). En lugar de dar vueltas
// despierto, el chip duerme en light sleep hasta que BUSY baje, o
// 50 ms como mucho por si se pierde el flanco.
void esperarDormido(const void*) {
  gpio_wakeup_enable((gpio_num_t)EPD_BUSY, GPIO_INTR_LOW_LEVEL);
  esp_sleep_enable_gpio_wakeup();
  esp_sleep_enable_timer_wakeup(50000);
  esp_light_sleep_start();
  gpio_wakeup_disable((gpio_num_t)EPD_BUSY);
}

struct Lectura { float t, h, p; bool real; };

Lectura medir() {
  Wire.begin(I2C_SDA, I2C_SCL);
  if (bme.begin(0x76) || bme.begin(0x77)) {
    bme.setSampling(Adafruit_BME280::MODE_FORCED);  // una medida
    bme.takeForcedMeasurement();
    return {bme.readTemperature(), bme.readHumidity(),
            bme.readPressure() / 100.0f, true};
  }
  const float k = despertares / 6.0f;          // SIMULADO
  return {20 + 4 * sinf(k), 50 + 10 * cosf(k), 1013, false};
}

void dibujar(const Lectura& l) {
  epd.fillScreen(GxEPD_WHITE);
  epd.setFont(&FreeSansBold18pt7b);
  epd.setCursor(6, 34);
  epd.printf("%.1f C", l.t);
  epd.setFont(&FreeSans9pt7b);
  epd.setCursor(6, 60);
  epd.printf("HR %.0f %%  %.0f hPa%s", l.h, l.p,
             l.real ? "" : " (sim)");
  epd.setCursor(6, 82);
  epd.printf("min %.1f  max %.1f", tMin, tMax);
  // Gráfica de las últimas 6 h: de 15 a 30 °C en 40 px
  const int x0 = 150, y0 = 120, alto = 40;
  epd.drawRect(x0 - 1, y0 - alto - 1, 2 * HISTORIA + 2, alto + 2,
               GxEPD_BLACK);
  for (int i = 0; i < HISTORIA; i++) {
    const float v = historia[(despertares + i) % HISTORIA];
    if (v < -50) continue;                     // aún sin dato
    const int y = y0 - constrain((int)((v - 15) * alto / 15), 0, alto);
    epd.fillRect(x0 + 2 * i, y, 2, 2, GxEPD_BLACK);
  }
  epd.setCursor(6, 120);
  epd.printf("#%lu", (unsigned long)despertares);
}

void dormir() {
  if (HIBERNAR_PANEL) epd.hibernate();   // RAM del panel perdida
  else epd.powerOff();                   // ≈ 20 µA, RAM conservada
  // RST y CS fijos durante el sueño: si flotan, el panel se reinicia
  gpio_hold_en((gpio_num_t)EPD_RST);
  gpio_hold_en((gpio_num_t)EPD_CS);
#if !SOC_GPIO_SUPPORT_HOLD_SINGLE_IO_IN_DSLP
  gpio_deep_sleep_hold_en();
#endif
  esp_sleep_enable_timer_wakeup(PERIODO_US);
  Serial.printf("despierto %lu ms; a dormir\n", millis());
  Serial.flush();
  esp_deep_sleep_start();
}

void setup() {
  Serial.begin(115200);
  gpio_hold_dis((gpio_num_t)EPD_RST);    // suelta lo que fijó dormir()
  gpio_hold_dis((gpio_num_t)EPD_CS);
  if (despertares == 0) {
    for (float& v : historia) v = -99;   // marca de «sin dato»
  }
  const Lectura l = medir();
  historia[despertares % HISTORIA] = l.t;
  tMin = min(tMin, l.t);
  tMax = max(tMax, l.t);
  despertares++;

  SPI.begin(EPD_SCK, -1, EPD_MOSI, EPD_CS);
  // initial = true solo la primera vez: después la imagen y la RAM
  // del panel siguen ahí y se puede refrescar en parcial
  const bool primera = despertares == 1 || HIBERNAR_PANEL;
  epd.init(115200, primera, 2, false);
  epd.epd2.setBusyCallback(esperarDormido);
  epd.setRotation(1);
  epd.setTextColor(GxEPD_BLACK);
  const bool completo = primera || despertares % COMPLETO_CADA == 0;
  if (completo) epd.setFullWindow();
  else epd.setPartialWindow(0, 0, epd.width(), epd.height());
  epd.firstPage();
  do { dibujar(l); } while (epd.nextPage());
  Serial.printf("%s; T %.2f C\n", completo ? "completo" : "parcial",
                l.t);
  dormir();
}

void loop() {}                           // no se llega nunca
