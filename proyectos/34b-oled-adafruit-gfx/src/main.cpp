// Capítulo 34 — OLED SSD1306 por I2C con Adafruit SSD1306 + GFX.
// Muestra la memoria que reserva begin(), escribe tildes y ñ con
// la fuente clásica (página de códigos 437) y mide display().
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#endif
constexpr uint8_t DIR_OLED = 0x3C;     // 0x3D si SA0 está a 1

// 400 kHz durante cada envío y 100 kHz al terminar (por defecto)
Adafruit_SSD1306 oled(128, 64, &Wire, -1, 400000, 100000);

// UTF-8 -> página de códigos 437 de la fuente clásica de GFX
String aCp437(const char *utf8) {
  String s;
  for (const uint8_t *p = (const uint8_t *)utf8; *p; p++) {
    if (*p == 0xC3 && p[1]) {
      switch (*++p) {
        case 0xA1: s += (char)0xA0; break;   // á
        case 0xA9: s += (char)0x82; break;   // é
        case 0xAD: s += (char)0xA1; break;   // í
        case 0xB3: s += (char)0xA2; break;   // ó
        case 0xBA: s += (char)0xA3; break;   // ú
        case 0xB1: s += (char)0xA4; break;   // ñ
        case 0x91: s += (char)0xA5; break;   // Ñ
        default:   s += '?';
      }
    } else if (*p == 0xC2 && p[1] == 0xB0) {  // °
      s += (char)0xF8; p++;
    } else {
      s += (char)*p;
    }
  }
  return s;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_SDA, PIN_SCL);
  const uint32_t libre0 = ESP.getFreeHeap();
  // SSD1306_SWITCHCAPVCC: la bomba de carga interna da la VCC
  // del panel; false: no vuelve a llamar a Wire.begin()
  if (!oled.begin(SSD1306_SWITCHCAPVCC, DIR_OLED, true, false)) {
    Serial.println("Sin memoria para el búfer de la OLED");
    for (;;) delay(1000);
  }
  Serial.printf("begin() ha reservado %lu bytes\n",
                (unsigned long)(libre0 - ESP.getFreeHeap()));
  oled.cp437(true);          // la tabla de la fuente, sin desplazar
  oled.setTextColor(SSD1306_WHITE);
}

void loop() {
  static uint32_t us = 0, n = 0;
  oled.clearDisplay();               // solo borra el búfer en RAM
  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.print(aCp437("Año: 2026  Señal"));
  oled.setCursor(0, 12);
  oled.print(aCp437("Temperatura 21,5°C"));
  oled.setTextSize(2);               // cada píxel se dibuja de 2 x 2
  oled.setCursor(0, 30);
  oled.printf("%5lu us", us);
  oled.drawFastHLine(0, 63, (n * 4) % 128, SSD1306_WHITE);
  const uint32_t t0 = micros();
  oled.display();                    // envía los 1024 B por I2C
  us = micros() - t0;
  if (++n % 50 == 0) Serial.printf("display(): %lu us\n", us);
}
