// Capítulo 36 — M5Stack CoreS3 con LovyanGFX en modo automático:
// la biblioteca reconoce la placa (ILI9342C por SPI a 40 MHz,
// táctil FT6336 en 0x38, luz por el AXP2101) y no hay que dar
// ningún pin. Mide el relleno de pantalla y dibuja con el dedo.
#include <Arduino.h>
#define LGFX_AUTODETECT
#include <LovyanGFX.hpp>
#include "gestos.h"

LGFX lcd;
Gestos gestos;
const char* NOMBRE[] = {"nada", "toque", "larga", "arrastre",
                        "izquierda", "derecha", "arriba", "abajo"};

void setup() {
  Serial.begin(115200);
  lcd.init();
  Serial.printf("Placa detectada: %d (board_t)\n", lcd.getBoard());
  lcd.setBrightness(160);
  const uint32_t t0 = micros();
  for (int i = 0; i < 30; i++) {
    lcd.fillScreen(i & 1 ? TFT_RED : TFT_BLUE);
  }
  const float fps = 30e6f / (micros() - t0);
  Serial.printf("%d × %d: %.1f fotogramas/s\n", lcd.width(),
                lcd.height(), fps);
  lcd.fillScreen(TFT_BLACK);
  lcd.setTextSize(2);
  lcd.drawString(String(fps, 1) + " fps", 4, 4);
}

void loop() {
  static uint32_t tPrevio = 0;
  const uint32_t ahora = millis();
  if (ahora - tPrevio < 10) return;
  tPrevio = ahora;
  int32_t x = 0, y = 0;
  const bool toca = lcd.getTouch(&x, &y);
  const Gesto g = gestos.actualizar(ahora, toca, x, y);
  if (toca) lcd.fillCircle(x, y, 3, TFT_GREEN);
  if (g == ARRIBA || g == ABAJO) lcd.fillScreen(TFT_BLACK);
  if (g != NADA && g != ARRASTRE) {
    Serial.printf("%lu ms  %s\n", ahora, NOMBRE[g]);
  }
}
