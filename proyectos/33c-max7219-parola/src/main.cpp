// Capítulo 33 — Matriz de LED de 32 x 8 (cuatro MAX7219 en cadena,
// módulos FC-16) por SPI con MD_Parola: texto que se desplaza, una
// ñ dibujada a mano y el brillo que cambia con el registro de
// intensidad (16 pasos).
#include <Arduino.h>
#include <SPI.h>
#include <MD_Parola.h>
#include <MD_MAX72xx.h>

// Pines SPI del capítulo 12 (MISO no se usa: el MAX7219 no contesta)
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SCK = 18, PIN_MISO = 19, PIN_MOSI = 23, PIN_CS = 4;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_SCK = 36, PIN_MISO = 37, PIN_MOSI = 35, PIN_CS = 34;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SCK = 12, PIN_MISO = 13, PIN_MOSI = 11, PIN_CS = 10;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_SCK = 6, PIN_MISO = 5, PIN_MOSI = 7, PIN_CS = 10;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SCK = 6, PIN_MISO = 2, PIN_MOSI = 7, PIN_CS = 18;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SCK = 4, PIN_MISO = 0, PIN_MOSI = 5, PIN_CS = 1;
#endif

constexpr auto TIPO = MD_MAX72XX::FC16_HW;  // el módulo más común
constexpr uint8_t MODULOS = 4;              // 4 x 8 = 32 columnas
MD_Parola matriz(TIPO, PIN_CS, MODULOS);    // usa el objeto SPI

// ñ: ancho 4 y una columna por byte, bit 0 arriba. Es la n de la
// fuente de MD_MAX72XX (124, 4, 4, 120) con la tilde en las filas 0-1
const uint8_t ENYE[] = {4, 0x7E, 0x05, 0x06, 0x79};
constexpr uint8_t COD_ENYE = 0xF1;          // ñ en Latin-1

char texto[] = "Feliz A" "\xF1" "o 2026 - ESP32";

void setup() {
  Serial.begin(115200);
  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS);  // antes que la
  matriz.begin();                     // biblioteca: su SPI.begin()
  matriz.addChar(COD_ENYE, ENYE);     // ya no cambia los pines
  matriz.setIntensity(4);             // 0..15
  matriz.displayText(texto, PA_CENTER, 40, 1000,
                     PA_SCROLL_LEFT, PA_SCROLL_LEFT);
}

void loop() {
  if (matriz.displayAnimate()) {      // true al terminar una pasada
    static uint8_t brillo = 0;
    brillo = (brillo + 5) % 16;       // 5, 10, 15, 4, 9...
    matriz.setIntensity(brillo);
    Serial.printf("Pasada terminada; intensidad %u de 15\n", brillo);
    matriz.displayReset();
  }
}
