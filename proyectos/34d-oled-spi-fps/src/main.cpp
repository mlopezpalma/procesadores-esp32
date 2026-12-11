// Capítulo 34 — La OLED de 128 x 64 por SPI de 4 hilos (U8g2).
// Envía la misma imagen a varias frecuencias de reloj y mide los
// fotogramas por segundo, para compararlos con el I2C de 34a.
#include <Arduino.h>
#include <SPI.h>
#include <U8g2lib.h>

#define OLED_SH1106 0    // el SH1106 solo admite 4 MHz (250 ns)

// Pines SPI del capítulo 12, más D/C y RES de la pantalla
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SCK = 18, PIN_MOSI = 23, PIN_CS = 4;
constexpr int PIN_DC = 27, PIN_RST = 33;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_SCK = 36, PIN_MOSI = 35, PIN_CS = 34;
constexpr int PIN_DC = 33, PIN_RST = 18;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SCK = 12, PIN_MOSI = 11, PIN_CS = 10;
constexpr int PIN_DC = 14, PIN_RST = 21;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_SCK = 6, PIN_MOSI = 7, PIN_CS = 10;
constexpr int PIN_DC = 4, PIN_RST = 3;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SCK = 6, PIN_MOSI = 7, PIN_CS = 18;
constexpr int PIN_DC = 19, PIN_RST = 20;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SCK = 4, PIN_MOSI = 5, PIN_CS = 1;
constexpr int PIN_DC = 2, PIN_RST = 3;
#endif

#if OLED_SH1106
U8G2_SH1106_128X64_NONAME_F_4W_HW_SPI oled(U8G2_R0, PIN_CS, PIN_DC,
                                          PIN_RST);
const uint32_t RELOJES[] = {1000000, 2000000, 4000000};
#else
U8G2_SSD1306_128X64_NONAME_F_4W_HW_SPI oled(U8G2_R0, PIN_CS, PIN_DC,
                                           PIN_RST);
// el SSD1306 pide 100 ns de periodo mínimo: 10 MHz
const uint32_t RELOJES[] = {1000000, 4000000, 8000000, 10000000};
#endif

void setup() {
  Serial.begin(115200);
  SPI.begin(PIN_SCK, -1, PIN_MOSI);   // U8g2 llamará a SPI.begin()
  oled.begin();                       // sin pines: no los cambia
}

void loop() {
  for (uint32_t hz : RELOJES) {
    oled.setBusClock(hz);
    constexpr int IMAGENES = 100;
    const uint32_t t0 = micros();
    for (int i = 0; i < IMAGENES; i++) {
      oled.clearBuffer();
      oled.setFont(u8g2_font_helvB10_tf);
      oled.setCursor(0, 14);
      oled.printf("SPI %lu MHz", hz / 1000000);
      oled.drawBox(i % 118, 30, 10, 10);   // algo que se mueve
      oled.sendBuffer();
    }
    const float us = (micros() - t0) / (float)IMAGENES;
    Serial.printf("%2lu MHz: %6.0f us por imagen, %5.1f imagenes/s\n",
                  hz / 1000000, us, 1e6f / us);
  }
  delay(2000);
}
