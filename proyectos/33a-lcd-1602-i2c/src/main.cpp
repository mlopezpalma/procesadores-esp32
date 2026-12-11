// Capítulo 33 — LCD 1602 con adaptador I2C PCF8574.
// Crea cuatro caracteres propios en la CGRAM (ñ, grado, barra de
// nivel y termómetro), escribe texto con tildes y mide cuánto tarda
// en escribir una línea completa de 16 caracteres.
#include <Arduino.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// Pines I2C por variante (los mismos del capítulo de I2C)
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#endif

constexpr uint8_t DIR_LCD = 0x27;   // PCF8574; 0x3F si es PCF8574A
constexpr uint32_t F_I2C = 100000;  // el PCF8574 llega a 100 kHz
LiquidCrystal_I2C lcd(DIR_LCD, 16, 2);

// Caracteres de 5 x 8: cada byte es una fila; los 5 bits bajos,
// de izquierda (bit 4) a derecha (bit 0)
uint8_t enye[8]   = {0x0D, 0x12, 0x00, 0x16, 0x19, 0x11, 0x11, 0x11};
uint8_t grado[8]  = {0x06, 0x09, 0x09, 0x06, 0x00, 0x00, 0x00, 0x00};
uint8_t barra[8]  = {0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F};
uint8_t termo[8]  = {0x04, 0x0A, 0x0A, 0x0E, 0x0E, 0x1F, 0x1F, 0x0E};
enum : uint8_t { C_ENYE = 0, C_GRADO = 1, C_BARRA = 2, C_TERMO = 3 };

// El LCD no conoce UTF-8: tildes fuera; la ñ, código 8 (= hueco 0
// de la CGRAM): un 0 en una cadena de C la daría por terminada
String aLcd(const char *utf8) {
  String s;
  for (const uint8_t *p = (const uint8_t *)utf8; *p; p++) {
    if (*p == 0xC3 && p[1]) {           // 2.º byte de á é í ó ú ñ
      switch (*++p) {
        case 0xA1: s += 'a'; break;
        case 0xA9: s += 'e'; break;
        case 0xAD: s += 'i'; break;
        case 0xB3: s += 'o'; break;
        case 0xBA: s += 'u'; break;
        case 0xB1: s += (char)(C_ENYE + 8); break;
        default:   s += '?';
      }
    } else {
      s += (char)*p;
    }
  }
  return s;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_SDA, PIN_SCL, F_I2C);  // antes que lcd.init()
  Wire.beginTransmission(DIR_LCD);
  if (Wire.endTransmission() != 0) {
    Serial.printf("No hay LCD en 0x%02X (¿0x3F?)\n", DIR_LCD);
  }
  lcd.init();                 // su Wire.begin() ya no hace nada
  lcd.backlight();
  lcd.createChar(C_ENYE, enye);   // la CGRAM se escribe primero
  lcd.createChar(C_GRADO, grado);
  lcd.createChar(C_BARRA, barra);
  lcd.createChar(C_TERMO, termo);
  lcd.clear();
  lcd.print(aLcd("Año 2026 señal"));
}

void loop() {
  static uint32_t n = 0;
  const float t = 20.0f + 5.0f * sinf(n * 0.2f);  // simulada
  const int nivel = (int)(t - 17.0f);   // 0..8 barras

  const uint32_t t0 = micros();
  lcd.setCursor(0, 1);
  lcd.write(C_TERMO);
  lcd.printf("%4.1f", t);
  lcd.write(C_GRADO);
  lcd.print("C ");
  for (int i = 0; i < 8; i++) lcd.write(i < nivel ? C_BARRA : ' ');
  const uint32_t dt = micros() - t0;   // 16 caracteres + 1 orden

  Serial.printf("T = %.1f, línea escrita en %lu us\n", t, dt);
  n++;
  delay(1000);
}
