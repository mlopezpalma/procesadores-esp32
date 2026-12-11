// Panel de 2,9" (GDEY029T94) con lo aprendido en el capítulo de tinta
// electrónica: el panel se apaga sin hibernar para conservar su RAM,
// así el refresco puede ser parcial (0,3 s frente a 3 s), con uno
// completo cada COMPLETO_CADA; RST y CS se fijan durante el sueño.
#include "pantalla.h"

#include <Fonts/FreeSans9pt7b.h>
#include <Fonts/FreeSansBold18pt7b.h>
#include <GxEPD2_BW.h>
#include <SPI.h>
#include <driver/gpio.h>

#include "config.h"
#include "pines.h"
#include "rtc.h"

static GxEPD2_BW<GxEPD2_290_GDEY029T94, GxEPD2_290_GDEY029T94::HEIGHT>
    epd(GxEPD2_290_GDEY029T94(EPD_CS, EPD_DC, EPD_RST, EPD_BUSY));

void pantalla::soltar() {
  gpio_hold_dis((gpio_num_t)EPD_RST);   // lo que fijó dormir()
  gpio_hold_dis((gpio_num_t)EPD_CS);
}

static void grafica(int x0, int y0, int alto) {
  // Últimas 3 h de temperatura, escala automática
  float lo = 99, hi = -99;
  for (float v : rtc.historia)
    if (!isnan(v)) lo = min(lo, v), hi = max(hi, v);
  if (hi < lo) return;                  // aún sin datos
  const float rango = max(hi - lo, 2.0f);
  epd.drawRect(x0 - 1, y0 - alto - 1, 2 * HISTORIA + 2, alto + 2,
               GxEPD_BLACK);
  for (int i = 0; i < HISTORIA; i++) {
    const float v = rtc.historia[(rtc.despertares + 1 + i) % HISTORIA];
    if (isnan(v)) continue;
    const int y = y0 - (int)((v - lo) / rango * alto);
    epd.fillRect(x0 + 2 * i, y - 1, 2, 2, GxEPD_BLACK);
  }
  epd.setCursor(x0, y0 + 14);
  epd.printf("%.0f..%.0f C, 3 h", lo, hi);
}

static void dibujar(const Lectura& l, bool enviado) {
  epd.fillScreen(GxEPD_WHITE);
  epd.setFont(&FreeSansBold18pt7b);
  epd.setCursor(4, 32);
  epd.printf("%.1f C", l.t);
  epd.setFont(&FreeSans9pt7b);
  epd.setCursor(4, 56);
  epd.printf("HR %.0f %%   %.0f hPa", l.hr, l.p);
  epd.setCursor(4, 78);
  if (l.co2 > 0) epd.printf("CO2 %d ppm", l.co2);
  else epd.print("CO2 --");
  epd.setCursor(4, 100);
  epd.printf("Luz %.0f lx", l.lux);
  epd.setCursor(4, 122);
  epd.printf("%.2f V  %s  #%lu", l.vbat, enviado ? "MQTT" : "sin red",
             (unsigned long)rtc.despertares);
  grafica(212, 92, 50);
}

void pantalla::mostrar(const Lectura& l, bool enviado) {
  SPI.begin(EPD_SCK, -1, EPD_MOSI, EPD_CS);
  const bool primera = rtc.despertares == 1;
  epd.init(115200, primera, 2, false);  // initial solo la 1.ª vez
  epd.setRotation(1);
  epd.setTextColor(GxEPD_BLACK);
  if (primera || rtc.despertares % COMPLETO_CADA == 0)
    epd.setFullWindow();
  else
    epd.setPartialWindow(0, 0, epd.width(), epd.height());
  epd.firstPage();
  do {
    dibujar(l, enviado);
  } while (epd.nextPage());
}

void pantalla::dormir() {
  epd.powerOff();                       // ≈ 20 µA, RAM conservada
  gpio_hold_en((gpio_num_t)EPD_RST);    // si flota, el panel se
  gpio_hold_en((gpio_num_t)EPD_CS);     // reinicia y pierde la RAM
#if !SOC_GPIO_SUPPORT_HOLD_SINGLE_IO_IN_DSLP
  gpio_deep_sleep_hold_en();
#endif
}
