// Capítulo 36 — T-Display S3 Touch: mide cuánto tarda en llenarse
// la pantalla por el bus i80 de 8 bits y reconoce gestos con el
// táctil capacitivo CST816 (con los umbrales de gestos.h).
#include <Arduino.h>
#include "gestos.h"
#include "pantalla.h"

constexpr int FOTOGRAMAS = 60;       // pantallas completas a medir
Pantalla lcd;
Gestos gestos;
const char* NOMBRE[] = {"nada", "toque", "larga", "arrastre",
                        "izquierda", "derecha", "arriba", "abajo"};

// Llena la pantalla FOTOGRAMAS veces y devuelve fotogramas/s.
float medirRelleno() {
  const uint16_t colores[] = {TFT_RED, TFT_GREEN, TFT_BLUE};
  const uint32_t t0 = micros();
  for (int i = 0; i < FOTOGRAMAS; i++) {
    lcd.fillScreen(colores[i % 3]);
  }
  lcd.waitDMA();
  const uint32_t dt = micros() - t0;
  return FOTOGRAMAS * 1e6f / dt;
}

void setup() {
  Serial.begin(115200);
  pinMode(LCD_POWER_ON, OUTPUT);     // alimenta el LCD con batería
  digitalWrite(LCD_POWER_ON, HIGH);
  lcd.init();
  lcd.setBrightness(180);
  const float fps = medirRelleno();
  Serial.printf("i80 8 bits a %lu Hz: %.1f fotogramas/s\n",
                (unsigned long)WR_HZ, fps);
  lcd.fillScreen(TFT_BLACK);
  lcd.setTextSize(2);
  lcd.drawString("Prueba gestos", 4, 4);
  lcd.drawString(String(fps, 1) + " fps", 4, 30);
}

void loop() {
  static uint32_t tPrevio = 0;
  const uint32_t ahora = millis();
  if (ahora - tPrevio < 10) return;   // 100 muestras por segundo
  tPrevio = ahora;
  int32_t x = 0, y = 0;
  const bool toca = lcd.getTouch(&x, &y);
  const Gesto g = gestos.actualizar(ahora, toca, x, y);
  if (toca) lcd.fillCircle(x, y, 3, TFT_YELLOW);
  if (g != NADA && g != ARRASTRE) {
    Serial.printf("%lu ms  %s\n", ahora, NOMBRE[g]);
    lcd.fillRect(0, 60, 170, 24, TFT_BLACK);
    lcd.drawString(NOMBRE[g], 4, 60);
  }
}
