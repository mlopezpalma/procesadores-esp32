// Capítulo 34 — OLED de 128 x 64 por I2C con U8g2.
// Dos interruptores: el controlador (SSD1306 o SH1106) y el búfer
// (completo de 1024 B o por páginas de 128 B). Escribe texto con
// tildes y ñ, anima una pelota y mide el tiempo de cada imagen.
#include <Arduino.h>
#include <Wire.h>
#include <U8g2lib.h>

#define OLED_SH1106 0      // 1 = módulo de 1,3" con SH1106
#define BUFER_COMPLETO 1   // 0 = por páginas (8 pasadas de 128 B)

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#endif
constexpr uint32_t F_I2C = 400000;   // modo rápido

// El nombre del constructor dice el controlador y el búfer:
// _F_ = completo, _1_ = una página
#if OLED_SH1106 && BUFER_COMPLETO
U8G2_SH1106_128X64_NONAME_F_HW_I2C oled(U8G2_R0);
#elif OLED_SH1106
U8G2_SH1106_128X64_NONAME_1_HW_I2C oled(U8G2_R0);
#elif BUFER_COMPLETO
U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0);
#else
U8G2_SSD1306_128X64_NONAME_1_HW_I2C oled(U8G2_R0);
#endif

int x = 10, y = 40, vx = 3, vy = 2;   // la pelota

void dibujar(uint32_t us_ultima) {
  oled.setFont(u8g2_font_helvR08_tf);  // _tf: incluye 160..255
  oled.drawUTF8(0, 9, "Pequeña canción: áéíóú");
  oled.setCursor(0, 20);
  oled.printf("Imagen: %lu us", us_ultima);
  oled.drawFrame(0, 24, 128, 40);
  oled.drawDisc(x, y, 4);
}

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_SDA, PIN_SCL, F_I2C);
  oled.setBusClock(F_I2C);
  oled.begin();               // inicia el controlador y lo enciende
  oled.enableUTF8Print();     // printf/print entienden UTF-8
  Serial.printf("Búfer de U8g2: %u bytes\n",
                (unsigned)(8 * oled.getBufferTileHeight() *
                           oled.getBufferTileWidth()));
}

void loop() {
  static uint32_t us_ultima = 0;
  x += vx; y += vy;                       // mueve y rebota
  if (x < 5 || x > 122) vx = -vx;
  if (y < 29 || y > 58) vy = -vy;

  const uint32_t t0 = micros();
#if BUFER_COMPLETO
  oled.clearBuffer();
  dibujar(us_ultima);
  oled.sendBuffer();                      // 1024 B de una vez
#else
  oled.firstPage();
  do {
    dibujar(us_ultima);                   // se repite en cada página
  } while (oled.nextPage());              // envía 128 B cada vez
#endif
  us_ultima = micros() - t0;

  static uint32_t n = 0;
  if (++n % 50 == 0) {
    Serial.printf("%lu us por imagen = %.1f imagenes/s\n", us_ultima,
                  1e6f / us_ultima);
  }
}
