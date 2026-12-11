// Capítulo 34, ejercicio 8 — Refrescar solo una zona de la OLED.
// Un reloj de décimas ocupa las páginas 0 y 1 (filas 0-15): en vez
// de enviar los 1024 B, se envían los 256 B de esas dos páginas con
// updateDisplayArea() y se comparan los dos tiempos.
#include <Arduino.h>
#include <Wire.h>
#include <U8g2lib.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#endif

U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0);

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  oled.setBusClock(400000);
  oled.begin();
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  oled.drawStr(0, 40, "Zona fija: no cambia");
  oled.drawFrame(0, 48, 128, 16);
  oled.sendBuffer();                 // la imagen completa, una vez
}

void loop() {
  static uint32_t n = 0;
  // Se borra y se redibuja en el búfer solo la franja de 16 filas
  oled.setDrawColor(0);
  oled.drawBox(0, 0, 128, 16);
  oled.setDrawColor(1);
  oled.setFont(u8g2_font_helvB12_tf);
  oled.setCursor(0, 14);
  oled.printf("%lu,%lu s", millis() / 1000, (millis() / 100) % 10);

  uint32_t t0 = micros();
  // Unidades de tesela de 8 x 8: x = 0, y = 0, 16 de ancho, 2 de alto
  oled.updateDisplayArea(0, 0, 16, 2);
  const uint32_t usZona = micros() - t0;

  if (++n % 100 == 0) {              // de vez en cuando, la completa
    t0 = micros();
    oled.sendBuffer();
    const uint32_t usTodo = micros() - t0;
    Serial.printf("zona: %lu us; imagen completa: %lu us\n", usZona,
                  usTodo);
  }
}
