// Capítulo 38 — Tinta electrónica de 2,9" (GDEY029T94, SSD1680)
// con GxEPD2: un refresco completo y luego refrescos parciales de
// un contador, con el tiempo de cada uno medido. Cada 5 parciales,
// uno completo (lo recomienda la hoja de datos del panel).
#include <Arduino.h>
#include <SPI.h>
#include <GxEPD2_BW.h>
#include <Fonts/FreeSansBold18pt7b.h>
#include "pines_epd.h"

constexpr int PARCIALES_SEGUIDOS = 5;
GxEPD2_BW<GxEPD2_290_GDEY029T94, GxEPD2_290_GDEY029T94::HEIGHT>
    epd(GxEPD2_290_GDEY029T94(EPD_CS, EPD_DC, EPD_RST, EPD_BUSY));

void pantallaCompleta() {
  epd.setFullWindow();
  epd.firstPage();
  do {
    epd.fillScreen(GxEPD_WHITE);
    epd.drawRect(0, 0, epd.width(), epd.height(), GxEPD_BLACK);
    epd.setCursor(10, 40);
    epd.print("Tinta electronica");
  } while (epd.nextPage());
}

// Solo la ventana del número: el resto del panel no se toca
void numeroParcial(int n) {
  epd.setPartialWindow(10, 60, 200, 50);
  epd.firstPage();
  do {
    epd.fillScreen(GxEPD_WHITE);
    epd.setCursor(12, 100);
    epd.print(n);
  } while (epd.nextPage());
}

void setup() {
  Serial.begin(115200);
  SPI.begin(EPD_SCK, -1, EPD_MOSI, EPD_CS);   // MISO no hace falta
  epd.init(115200, true, 2, false);   // diagnóstico por serie
  epd.setRotation(1);                 // apaisada: 296 × 128
  epd.setFont(&FreeSansBold18pt7b);
  epd.setTextColor(GxEPD_BLACK);
  uint32_t t0 = millis();
  pantallaCompleta();
  Serial.printf("completo: %lu ms\n", millis() - t0);
  for (int n = 1; n <= 12; n++) {
    t0 = millis();
    if (n % (PARCIALES_SEGUIDOS + 1) == 0) pantallaCompleta();
    numeroParcial(n);
    Serial.printf("%2d %s: %lu ms\n", n,
                  n % (PARCIALES_SEGUIDOS + 1) ? "parcial" : "completo",
                  millis() - t0);
    delay(1000);
  }
  epd.hibernate();                    // ≈ 1 µA, pierde la RAM
  Serial.println("panel en hibernación: la imagen se queda");
}

void loop() {}
