// Capítulo 35 — Primera prueba de una TFT con LovyanGFX.
// Dibuja las barras de RGB565 (32 niveles de rojo y azul, 64 de
// verde), mide cuánto tarda en rellenar la pantalla entera y
// regula la retroiluminación con LEDC y corrección de gamma.
#include <Arduino.h>
#include "pantalla.h"

LGFX tft;
constexpr uint32_t F_PWM = 5000;     // Hz: sin parpadeo visible
constexpr uint8_t BITS_PWM = 10;     // 1024 niveles

// Brillo percibido 0..100 % -> ciclo de trabajo (gamma 2,2):
// el ojo es más sensible a los cambios con poca luz
uint32_t cicloGamma(float porcentaje) {
  const float rel = powf(porcentaje / 100.0f, 2.2f);
  return (uint32_t)(rel * ((1u << BITS_PWM) - 1) + 0.5f);
}

void barras() {
  const int w = tft.width();
  for (int x = 0; x < w; x++) {
    const uint8_t v = x * 255 / (w - 1);    // 0..255 de izq. a dcha.
    tft.drawFastVLine(x, 0, 60, tft.color565(v, 0, 0));
    tft.drawFastVLine(x, 60, 60, tft.color565(0, v, 0));
    tft.drawFastVLine(x, 120, 60, tft.color565(0, 0, v));
    tft.drawFastVLine(x, 180, 60, tft.color565(v, v, v));
  }
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_BL, F_PWM, BITS_PWM);   // API 3.x: pin, Hz, bits
  ledcWrite(PIN_BL, cicloGamma(100));
  tft.init();
  tft.setRotation(0);                    // vertical: 240 x 320

  // Tiempo de rellenar los 240 x 320 píxeles (153 600 B por SPI)
  const uint32_t t0 = micros();
  tft.fillScreen(TFT_BLUE);
  const uint32_t us = micros() - t0;
  Serial.printf("fillScreen: %lu us (%.1f imagenes/s)\n", us,
                1e6f / us);

  tft.fillScreen(TFT_BLACK);
  barras();
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.setTextSize(2);
  tft.setCursor(8, 250);
  tft.printf("RGB565  %lu us", us);
  tft.setCursor(8, 280);
  tft.print(PANEL_ILI9341 ? "ILI9341" : "ST7789");
}

void loop() {
  // Rampa de brillo percibido 100 % -> 5 % -> 100 %, en 4 s
  for (int p = 100; p >= 5; p -= 5) {
    ledcWrite(PIN_BL, cicloGamma(p));
    delay(100);
  }
  for (int p = 5; p <= 100; p += 5) {
    ledcWrite(PIN_BL, cicloGamma(p));
    delay(100);
  }
  Serial.printf("Ciclo al 50 %% percibido: %lu de %u\n",
                cicloGamma(50), (1u << BITS_PWM) - 1);
}
