// Ejercicio 36.9 — 36a con doble toque: un doble toque borra la
// pantalla. Usa la calibración que 36a guardó en NVS.
#include <Arduino.h>
#include <Preferences.h>
#include "calibracion.h"
#include "doble_toque.h"
#include "pantalla.h"
#include "xpt2046.h"

#if CONFIG_IDF_TARGET_ESP32
SPIClass busTactil(VSPI);
#else
SPIClass busTactil(HSPI);
#endif
Pantalla lcd;
Xpt2046 tactil(busTactil, T_CS, T_SPI_HZ);
Afin cal = {0.0862f, 0.0f, -21.6f, 0.0f, -0.0667f, 260.0f};
DobleToque gestos;

void setup() {
  Serial.begin(115200);
  lcd.init();
  lcd.setRotation(1);
  busTactil.begin(T_CLK, T_DO, T_DIN, T_CS);
  tactil.begin();
  Preferences nvs;
  nvs.begin("tactil", true);
  nvs.getBytes("afin", &cal, sizeof(cal));
  nvs.end();
  lcd.fillScreen(TFT_BLACK);
}

void loop() {
  static uint32_t tPrevio = 0;
  const uint32_t ahora = millis();
  if (ahora - tPrevio < 10) return;
  tPrevio = ahora;
  const Xpt2046::Lectura l = tactil.leerTodo();
  const bool toca = l.z1 >= 80;
  float xs = 0, ys = 0;
  if (toca) aplicarAfin(cal, l.x, l.y, xs, ys);
  const uint8_t e = gestos.actualizar(ahora, toca, xs, ys);
  if (toca) lcd.fillCircle(xs, ys, 2, TFT_YELLOW);
  if (e == DOBLE) {
    lcd.fillScreen(TFT_BLACK);
    Serial.println("doble toque");
  } else if (e == TOQUE) {
    Serial.println("toque");
  }
}
